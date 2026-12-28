from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query
from sqlalchemy import select

from app.auth import User
from app.core.dependencies import RT
from app.db.models import Conversation, Project, Resource, Task
from app.domain.exceptions import Fault
from app.schemas.common import Item, Title
from app.services.records import notice, owned

router = APIRouter(tags=["projects"])
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0, le=1000000)]


@router.get("/projects")
async def projects(rt: RT, user: User, limit: Limit = 50, offset: Offset = 0) -> list[Item]:
    async with rt.db() as db:
        rows = await db.scalars(
            select(Project)
            .where(Project.owner == user.id)
            .order_by(Project.created_at.desc(), Project.id)
            .limit(limit)
            .offset(offset)
        )
        return [Item.model_validate(x) for x in rows]


@router.post("/projects", status_code=201)
async def create_project(rt: RT, user: User, body: Title) -> Item:
    async with rt.db.begin() as db:
        row = Project(owner=user.id, title=body.title)
        db.add(row)
        await db.flush()
        notice(db, row, "project.created")
        return Item.model_validate(row)


@router.delete("/projects/{id}", status_code=204)
async def delete_project(rt: RT, user: User, id: UUID):
    async with rt.db.begin() as db:
        row = await owned(db, Project, user.id, id, lock=True)
        for model in (Conversation, Task, Resource):
            if await db.scalar(select(model.id).where(model.project_id == id)):
                raise Fault(409, "in_use", "O projeto ainda possui vínculos.")
        notice(db, row, "project.deleted")
        await db.delete(row)


@router.get("/projects/{id}")
async def project_detail(id: UUID, rt: RT, user: User) -> Item:
    async with rt.db() as db:
        return Item.model_validate(await owned(db, Project, user.id, id))
