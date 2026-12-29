from uuid import UUID

from fastapi import APIRouter

import app.services.ai.containers as use_cases
from app.auth import User
from app.core.dependencies import RT
from app.schemas.common import Title
from app.schemas.workspace.files import FileView

router = APIRouter(prefix="/containers", tags=["containers"])


@router.post("", status_code=201)
async def create(rt: RT, user: User, body: Title) -> FileView:
    return await use_cases.create(rt, user, body)


@router.get("")
async def list_owned(rt: RT, user: User) -> list[FileView]:
    return await use_cases.list_owned(rt, user)


@router.get("/{key}")
async def get(rt: RT, user: User, key: UUID) -> FileView:
    return await use_cases.get(rt, user, key)


@router.post("/{key}/files/{file_id}", status_code=201)
async def attach(rt: RT, user: User, key: UUID, file_id: UUID) -> FileView:
    return await use_cases.attach(rt, user, key, file_id)


@router.post("/{key}/sync")
async def synchronize(rt: RT, user: User, key: UUID) -> list[FileView]:
    return await use_cases.synchronize(rt, user, key)


@router.delete("/{key}", status_code=202)
async def remove(rt: RT, user: User, key: UUID):
    return await use_cases.remove(rt, user, key)
