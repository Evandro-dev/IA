from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, Request
from starlette.datastructures import UploadFile

import app.services.storage.files as use_cases
from app.ai.files import download
from app.api.streaming import ManagedStream
from app.core.dependencies import RT, User
from app.core.rate_limit import throttle
from app.db.repositories import storage_report
from app.domain.exceptions import Fault
from app.schemas.workspace.files import FileView
from app.schemas.workspace.retention import Keep
from app.services.storage import objects as storage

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
        return await use_cases.store(file, user, rt)


@router.get("")
async def files(rt: RT, user: User, conversation_id: UUID | None = None) -> list[FileView]:
    return await use_cases.files(rt, user, conversation_id)


@router.get("/{id}")
async def metadata(rt: RT, user: User, id: UUID) -> FileView:
    return await use_cases.metadata(rt, user, id)


@router.get("/{id}/content")
async def content(rt: RT, user: User, id: UUID):
    file = await use_cases.find_file(rt, user, id)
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
    return await use_cases.discard(rt, user, id)


@router.post("/{id}/keep", status_code=201)
async def keep(rt: RT, user: User, id: UUID, body: Keep) -> FileView:
    return await use_cases.keep(rt, user, id, body)


@router.get("/storage/usage")
async def report(
    rt: RT, user: User, offset: int = 0, category: storage_report.Category | None = None
):
    return await use_cases.report(rt, user, offset, category)
