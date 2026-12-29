from uuid import UUID

from sqlalchemy import select, true
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Audit, Task


async def list_public(
    db: AsyncSession, owner: UUID, project_id: UUID | None, kinds: tuple[str, ...]
):
    return await db.scalars(
        select(Task)
        .where(
            Task.owner == owner,
            Task.kind.in_(kinds),
            Task.project_id == project_id if project_id else true(),
        )
        .order_by(Task.created_at.desc())
        .limit(50)
    )


async def events(db: AsyncSession, owner: UUID, id: UUID):
    return await db.execute(
        select(Audit.created_at, Audit.event)
        .where(Audit.owner == owner, Audit.target == id)
        .order_by(Audit.created_at)
    )


async def approval(db: AsyncSession, owner: UUID, task_id: UUID):
    return await db.scalar(
        select(Audit.id).where(
            Audit.owner == owner, Audit.target == task_id, Audit.event == "task.approve"
        )
    )


async def maintenance(db: AsyncSession, owner: UUID):
    return await db.execute(
        select(Task.id, Task.kind, Task.state, Task.failure, Task.attempts, Task.created_at)
        .where(Task.owner == owner, Task.kind.in_(("capture", "cleanup")), Task.state != "done")
        .order_by(Task.created_at)
        .limit(100)
    )


def add_task(db: AsyncSession, row: Task) -> None:
    db.add(row)
