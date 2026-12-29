from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Conversation, Resource, Run, Session, Task


async def expire_sessions(db: AsyncSession, now: datetime):
    return await db.execute(delete(Session).where(Session.expires_at <= now))


async def interrupt_stale(db: AsyncSession, now: datetime):
    return await db.execute(
        update(Run)
        .where(Run.status == "running", Run.created_at < now - timedelta(minutes=10))
        .values(status="interrupted", finished_at=now)
    )


async def removed_conversations(db: AsyncSession):
    return await db.scalars(
        select(Conversation)
        .where(Conversation.removed_at.is_not(None))
        .limit(50)
        .with_for_update(skip_locked=True)
    )


async def expired_files(db: AsyncSession, now: datetime):
    return await db.scalars(
        select(Resource)
        .where(
            Resource.expires_at <= now,
            Resource.deleting.is_(False),
            Resource.saved.is_(False),
            Resource.project_id.is_(None),
            Resource.conversation_id.is_(None),
        )
        .limit(50)
        .with_for_update(skip_locked=True)
    )


async def next_job(db: AsyncSession):
    return await db.scalar(
        select(Task)
        .where(Task.state.in_(["queued", "running"]), Task.available_at <= func.now())
        .order_by(Task.available_at, Task.id)
        .limit(1)
        .with_for_update(skip_locked=True)
    )


async def cleanup_file(db: AsyncSession, job: Task):
    return await db.scalar(
        select(Resource).where(
            Resource.id == job.payload["resource"],
            Resource.owner == job.owner,
            Resource.deleting.is_(True),
        )
    )


async def artifact(db: AsyncSession, job: Task):
    return await db.scalar(
        select(Resource).where(Resource.id == job.payload["resource"], Resource.owner == job.owner)
    )


async def lock_lease(db: AsyncSession, job: Task):
    return await db.scalar(
        select(Task)
        .where(Task.id == job.id, Task.lease == job.lease, Task.state == "running")
        .with_for_update()
    )


async def remove(db: AsyncSession, resource_id: UUID):
    return await db.execute(delete(Resource).where(Resource.id == resource_id))
