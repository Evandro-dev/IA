from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Conversation, Project, Resource, Task


async def list_owned(db: AsyncSession, owner: UUID, limit: int, offset: int):
    return await db.scalars(
        select(Project)
        .where(Project.owner == owner)
        .order_by(Project.created_at.desc(), Project.id)
        .limit(limit)
        .offset(offset)
    )


async def create(db: AsyncSession, owner: UUID, title: str) -> Project:
    row = Project(owner=owner, title=title)
    db.add(row)
    await db.flush()
    return row


async def has_links(db: AsyncSession, project_id: UUID) -> bool:
    for model in (Conversation, Task, Resource):
        if await db.scalar(select(model.id).where(model.project_id == project_id)):
            return True
    return False


async def remove_project(db: AsyncSession, row: Project) -> None:
    await db.delete(row)
