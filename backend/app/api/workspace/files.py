from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, Request
from starlette.datastructures import UploadFile

import app.services.storage.files as use_cases
from app.api.streaming import ManagedStream
from app.core.dependencies import RT, User
from app.core.rate_limit import throttle
from app.domain.exceptions import Fault
from app.domain.storage import Category
from app.schemas.common import Problem
from app.schemas.workspace.files import FileView
from app.schemas.workspace.retention import Keep

router = APIRouter(prefix="/files", tags=["files"])


@router.post(
    "",
    status_code=201,
    responses={413: {"model": Problem}, 415: {"model": Problem}, 422: {"model": Problem}},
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


@router.get(
    "/{id}/content",
    response_class=ManagedStream,
    responses={
        200: {
            "headers": {"Content-Disposition": {"schema": {"type": "string"}}},
            "content": {
                "application/octet-stream": {"schema": {"type": "string", "format": "binary"}}
            },
        },
        404: {"model": Problem},
        409: {"model": Problem},
    },
)
async def content(rt: RT, user: User, id: UUID):
    filename, chunks = await use_cases.open_content(rt, user, id)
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
        headers={"Content-Disposition": "attachment; filename*=UTF-8''" + quote(filename, safe="")},
    )


@router.delete("/{id}", status_code=202)
async def discard(rt: RT, user: User, id: UUID):
    return await use_cases.discard(rt, user, id)


@router.post("/{id}/keep", status_code=201)
async def keep(rt: RT, user: User, id: UUID, body: Keep) -> FileView:
    return await use_cases.keep(rt, user, id, body)


@router.get("/storage/usage")
async def report(rt: RT, user: User, offset: int = 0, category: Category | None = None):
    return await use_cases.report(rt, user, offset, category)
