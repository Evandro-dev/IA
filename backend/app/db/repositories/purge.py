from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Resource, Run


async def running(db: AsyncSession, chat_id: UUID):
    return await db.scalar(
        select(Run.id).where(Run.conversation_id == chat_id, Run.status == "running")
    )


async def lock_files(db: AsyncSession, chat_id: UUID, owner: UUID):
    return await db.scalars(
        select(Resource)
        .where(Resource.conversation_id == chat_id, Resource.owner == owner)
        .with_for_update()
    )


async def requests(db: AsyncSession, chat_id: UUID):
    return await db.scalars(select(Run.request_id).where(Run.conversation_id == chat_id))


async def delete_runs(db: AsyncSession, chat_id: UUID):
    return await db.execute(delete(Run).where(Run.conversation_id == chat_id))
