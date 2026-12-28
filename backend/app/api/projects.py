from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

import app.services.workspace.projects as use_cases
from app.auth import User
from app.core.dependencies import RT
from app.schemas.common import Item, Title

router = APIRouter(tags=["projects"])
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0, le=1000000)]


@router.get("/projects")
async def projects(rt: RT, user: User, limit: Limit = 50, offset: Offset = 0) -> list[Item]:
    return await use_cases.projects(rt, user, limit, offset)


@router.post("/projects", status_code=201)
async def create_project(rt: RT, user: User, body: Title) -> Item:
    return await use_cases.create_project(rt, user, body)


@router.delete("/projects/{id}", status_code=204)
async def delete_project(rt: RT, user: User, id: UUID):
    return await use_cases.delete_project(rt, user, id)


@router.get("/projects/{id}")
async def project_detail(id: UUID, rt: RT, user: User) -> Item:
    return await use_cases.project_detail(id, rt, user)
