from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Path

import app.services.workspace.notes as use_cases
from app.auth import User
from app.core.dependencies import RT
from app.schemas.workspace.memory import Note

router = APIRouter(tags=["memory"])
Key = Annotated[str, Path(pattern=r"^[A-Za-z0-9_-]{1,60}$")]


@router.get("/memory")
@router.get("/conversations/{id}/memory")
async def notes(
    rt: RT, user: User, id: UUID | None = None, project_id: UUID | None = None
) -> dict[str, str]:
    return await use_cases.notes(rt, user, id, project_id)


@router.get("/memory/entries")
async def entries(rt: RT, user: User, id: UUID | None = None, project_id: UUID | None = None):
    return await use_cases.entries(rt, user, id, project_id)


@router.put("/memory/{key}")
@router.put("/conversations/{id}/memory/{key}")
async def remember(
    rt: RT, user: User, key: Key, body: Note, id: UUID | None = None, project_id: UUID | None = None
) -> Note:
    return await use_cases.remember(rt, user, key, body, id, project_id)


@router.delete("/memory/{key}", status_code=204)
@router.delete("/conversations/{id}/memory/{key}", status_code=204)
async def forget(
    rt: RT,
    user: User,
    key: Key,
    id: UUID | None = None,
    project_id: UUID | None = None,
    version: int | None = None,
):
    return await use_cases.forget(rt, user, key, id, project_id, version)
