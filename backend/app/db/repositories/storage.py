from uuid import UUID

from sqlalchemy import func, select, text, tuple_
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Resource

LOCK = 703821


async def lock(db: AsyncSession):
    await db.execute(text(f"select pg_advisory_xact_lock({LOCK})"))


def available_local():
    # Expiry of a remote reference is independent from the local object.
    return (
        Resource.digest.is_(None)
        | Resource.saved.is_(True)
        | Resource.conversation_id.is_not(None)
        | Resource.project_id.is_not(None)
        | Resource.expires_at.is_(None)
        | (Resource.expires_at > func.now())
    )


async def usage(db: AsyncSession, owner: UUID | None):
    query = (
        select(Resource.owner, Resource.digest, func.max(Resource.size).label("size"))
        .where(Resource.digest.is_not(None))
        .group_by(Resource.owner, Resource.digest)
    )
    if owner:
        query = query.where(Resource.owner == owner)
    return int(await db.scalar(select(func.sum(query.subquery().c.size))) or 0)


async def existing(db: AsyncSession, owner: UUID, digest: str):
    return await db.scalar(
        select(Resource.id).where(Resource.owner == owner, Resource.digest == digest).limit(1)
    )


async def other_reference(db: AsyncSession, item: Resource):
    return await db.scalar(
        select(Resource.id)
        .where(Resource.owner == item.owner, Resource.digest == item.digest, Resource.id != item.id)
        .limit(1)
    )


async def referenced(db: AsyncSession, batch):
    return await db.execute(
        select(Resource.owner, Resource.digest)
        .where(tuple_(Resource.owner, Resource.digest).in_(batch))
        .distinct()
    )
