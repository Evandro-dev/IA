import asyncio
from contextlib import suppress
from datetime import UTC, datetime, timedelta
from uuid import UUID

from openai import OpenAIError

import app.db.repositories.resources as library
from app.ai.files import TTL, delete_remote, download, inspect_text, upload
from app.core.principal import Principal
from app.core.runtime import Runtime
from app.db.models import Project, Resource
from app.db.repositories import storage_report
from app.db.repositories.audit import notice
from app.db.repositories.ownership import idle, owned
from app.db.repositories.resources import add_resource
from app.db.repositories.storage import lock
from app.domain.exceptions import Fault, missing
from app.domain.files import validate_header
from app.domain.gif import require_static_gif
from app.domain.storage import Category
from app.domain.uploads import IncomingFile
from app.schemas.workspace.files import FileView
from app.schemas.workspace.retention import Keep
from app.services.identity.sessions import locked
from app.services.storage import objects as storage
from app.services.workspace.records import enqueue_cleanup


async def store(file: IncomingFile, user: Principal, rt: Runtime) -> FileView:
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
            add_resource(db, item)
            await db.flush()
            notice(db, item, "file.created")
        return FileView.model_validate(item)
    async with rt.db.begin() as db:
        await locked(db, rt.cfg, user.id, user.session)
    if mime == "image/gif":
        await asyncio.to_thread(require_static_gif, file.file)
    remote = await upload(rt.ai, file.file, name, mime, size)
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
            add_resource(db, item)
            await db.flush()
            notice(db, item, "file.created")
    except Exception, asyncio.CancelledError:
        with suppress(OpenAIError):
            await asyncio.shield(delete_remote(rt.ai, item))
        raise
    return FileView.model_validate(item)


async def find_file(rt: Runtime, user: Principal, id: UUID):
    async with rt.db() as db:
        file = await owned(db, Resource, user.id, id)
        if (
            file.kind not in {"file", "artifact", "image"}
            or file.deleting
            or (file.digest and storage.expired(file))
        ):
            raise missing()
        return file


async def files(
    rt: Runtime, user: Principal, conversation_id: UUID | None = None
) -> list[FileView]:
    async with rt.db() as db:
        rows = await library.list_files(db, user.id, conversation_id)
        return [FileView.model_validate(x) for x in rows]


async def metadata(rt: Runtime, user: Principal, id: UUID) -> FileView:
    return FileView.model_validate(await find_file(rt, user, id))


async def discard(rt: Runtime, user: Principal, id: UUID):
    async with rt.db.begin() as db:
        item = await owned(db, Resource, user.id, id, lock=True)
        if item.kind not in {"file", "artifact", "image"}:
            raise missing()
        if item.conversation_id:
            await idle(db, item.conversation_id)
        enqueue_cleanup(db, item)
    return {"status": "queued"}


async def keep(rt: Runtime, user: Principal, id: UUID, body: Keep) -> FileView:
    async with rt.db.begin() as db:
        item = await owned(db, Resource, user.id, id, lock=True)
        if not item.digest or item.deleting or storage.expired(item):
            raise missing()
        if body.project_id:
            await owned(db, Project, user.id, body.project_id)
        await lock(db)
        row = await library.kept_copy(db, user.id, item.digest, body.project_id)
        if not row:
            row = storage.local_file(rt.cfg, user.id, item.name, item.mime)
            row.digest, row.size, row.project_id, row.saved, row.expires_at = (
                item.digest,
                item.size,
                body.project_id,
                True,
                None,
            )
            add_resource(db, row)
            await db.flush()
            notice(db, row, "file.kept")
        return FileView.model_validate(row)


async def report(rt: Runtime, user: Principal, offset: int = 0, category: Category | None = None):
    if not 0 <= offset <= 1000000:
        raise Fault(422, "page", "Página inválida.")
    async with rt.db() as db:
        data = await storage_report.report(db, user.id, offset, category)
        return {**data, "limit": rt.cfg.storage_user_mib * storage.MIB}


async def open_content(rt: Runtime, user: Principal, id: UUID):
    file = await find_file(rt, user, id)
    chunks = storage.local_chunks(rt.cfg, file) if file.digest else download(rt.ai, file)
    return file.name, chunks
