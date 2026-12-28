import asyncio
from contextlib import suppress
from datetime import UTC, datetime, timedelta
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, Request
from openai import OpenAIError
from sqlalchemy import select
from starlette.datastructures import UploadFile

from app.ai.files import TTL, delete_remote, download, inspect_text, upload
from app.api.streaming import ManagedStream
from app.auth import User, throttle
from app.core.dependencies import RT
from app.db.models import Project, Resource
from app.db.repositories.audit import notice
from app.db.repositories.ownership import idle, owned, visible_resources
from app.domain.exceptions import Fault, missing
from app.domain.files import validate_header
from app.schemas.workspace.files import FileView
from app.schemas.workspace.retention import Keep
from app.services import storage, storage_report
from app.services.identity.sessions import locked
from app.services.records import enqueue_cleanup

router = APIRouter(prefix="/files", tags=["files"])


@router.post(
    "",
    status_code=201,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "multipart/form-data": {
                    "schema": {
                        "type": "object",
                        "required": ["file"],
                        "properties": {"file": {"type": "string", "format": "binary"}},
                    }
                }
            },
        }
    },
)
async def send(request: Request, user: User, rt: RT) -> FileView:
    await throttle(rt, f"upload:{user.id}", 12)
    # Parse multipart only after session, origin, CSRF and rate checks.
    async with request.form(max_files=1, max_fields=0) as form:
        file = form.get("file")
        if not isinstance(file, UploadFile):
            raise Fault(422, "file", "Arquivo ausente.")
        return await store(file, user, rt)


async def store(file: UploadFile, user: User, rt: RT) -> FileView:
    size = file.size or 0
    name = file.filename or ""
    if not 0 < size <= rt.cfg.max_upload_mb * 1024**2:
        raise Fault(413, "size", "Tamanho inválido.")
    mime = validate_header(name, file.content_type or "", await file.read(8192))
    await file.seek(0)
    if mime == "text/plain":
        await inspect_text(file)
    if rt.cfg.objects_dir and (rt.cfg.simulated or rt.provider):

        async def chunks():
            while part := await file.read(256 * 1024):
                yield part

        item = storage.local_file(rt.cfg, user.id, name, mime)
        async with rt.db.begin() as db:
            await storage.publish(
                db,
                rt.cfg,
                item,
                chunks(),
                authorize=lambda: locked(db, rt.cfg, user.id, user.session),
            )
            db.add(item)
            await db.flush()
            notice(db, item, "file.created")
        return FileView.model_validate(item)
    async with rt.db.begin() as db:
        await locked(db, rt.cfg, user.id, user.session)
    remote = await upload(rt.ai, file, name, mime, size)
    item = Resource(
        owner=user.id,
        remote=remote,
        kind="file",
        name=name,
        mime=mime,
        size=size,
        expires_at=datetime.now(UTC) + timedelta(seconds=TTL),
    )
    try:
        async with rt.db.begin() as db:
            await locked(db, rt.cfg, user.id, user.session)
            db.add(item)
            await db.flush()
            notice(db, item, "file.created")
    except Exception, asyncio.CancelledError:
        with suppress(OpenAIError):
            await asyncio.shield(delete_remote(rt.ai, item))
        raise
    return FileView.model_validate(item)


@router.get("")
async def files(rt: RT, user: User, conversation_id: UUID | None = None) -> list[FileView]:
    async with rt.db() as db:
        rows = await db.scalars(
            select(Resource)
            .where(
                Resource.owner == user.id,
                Resource.kind.in_(["file", "artifact", "image"]),
                Resource.conversation_id == conversation_id,
                Resource.deleting.is_(False),
                storage.available_local(),
                visible_resources(),
            )
            .order_by(Resource.created_at.desc())
            .limit(100)
        )
        return [FileView.model_validate(x) for x in rows]


async def find_file(rt: RT, user: User, id: UUID):
    async with rt.db() as db:
        file = await owned(db, Resource, user.id, id)
        if (
            file.kind not in {"file", "artifact", "image"}
            or file.deleting
            or (file.digest and storage.expired(file))
        ):
            raise missing()
        return file


@router.get("/{id}")
async def metadata(rt: RT, user: User, id: UUID) -> FileView:
    return FileView.model_validate(await find_file(rt, user, id))


@router.get("/{id}/content")
async def content(rt: RT, user: User, id: UUID):
    file = await find_file(rt, user, id)
    chunks = storage.local_chunks(rt.cfg, file) if file.digest else download(rt.ai, file)
    first = await anext(chunks, b"")

    async def body():
        try:
            yield first
            async for chunk in chunks:
                yield chunk
        finally:
            await chunks.aclose()

    return ManagedStream(
        body(),
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": "attachment; filename*=UTF-8''" + quote(file.name, safe="")
        },
    )


@router.delete("/{id}", status_code=202)
async def discard(rt: RT, user: User, id: UUID):
    async with rt.db.begin() as db:
        item = await owned(db, Resource, user.id, id, lock=True)
        if item.kind not in {"file", "artifact", "image"}:
            raise missing()
        if item.conversation_id:
            await idle(db, item.conversation_id)
        enqueue_cleanup(db, item)
    return {"status": "queued"}


@router.post("/{id}/keep", status_code=201)
async def keep(rt: RT, user: User, id: UUID, body: Keep) -> FileView:
    async with rt.db.begin() as db:
        item = await owned(db, Resource, user.id, id, lock=True)
        if not item.digest or item.deleting or storage.expired(item):
            raise missing()
        if body.project_id:
            await owned(db, Project, user.id, body.project_id)
        await storage.lock(db)
        row = await db.scalar(
            select(Resource).where(
                Resource.owner == user.id,
                Resource.digest == item.digest,
                Resource.saved.is_(True),
                Resource.project_id == body.project_id,
                Resource.deleting.is_(False),
                storage.available_local(),
                visible_resources(),
            )
        )
        if not row:
            row = storage.local_file(rt.cfg, user.id, item.name, item.mime)
            row.digest, row.size, row.project_id, row.saved, row.expires_at = (
                item.digest,
                item.size,
                body.project_id,
                True,
                None,
            )
            db.add(row)
            await db.flush()
            notice(db, row, "file.kept")
        return FileView.model_validate(row)


@router.get("/storage/usage")
async def report(
    rt: RT, user: User, offset: int = 0, category: storage_report.Category | None = None
):
    if not 0 <= offset <= 1000000:
        raise Fault(422, "page", "Página inválida.")
    async with rt.db() as db:
        data = await storage_report.report(db, user.id, offset, category)
        return {**data, "limit": rt.cfg.storage_user_mib * storage.MIB}
