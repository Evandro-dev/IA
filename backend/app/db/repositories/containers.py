from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Resource
from app.db.repositories.ownership import visible_resources


async def list_owned(db: AsyncSession, owner: UUID):
    return await db.scalars(
        select(Resource)
        .where(
            Resource.owner == owner,
            Resource.kind == "container",
            Resource.deleting.is_(False),
            visible_resources(),
        )
        .order_by(Resource.created_at.desc())
        .limit(100)
    )


async def attach_remote(
    db: AsyncSession, owner: UUID, remote: str, holder: Resource, name: str, size: int
):
    return await db.execute(
        insert(Resource)
        .values(
            owner=owner,
            kind="artifact",
            remote=remote,
            parent=holder.remote,
            conversation_id=holder.conversation_id,
            name=name,
            mime="application/octet-stream",
            size=size,
        )
        .on_conflict_do_nothing()
    )


async def attachments(db: AsyncSession, parent: str, owner: UUID):
    return await db.scalars(
        select(Resource)
        .where(
            Resource.parent == parent,
            Resource.owner == owner,
            Resource.deleting.is_(False),
            visible_resources(),
        )
        .limit(100)
    )


async def lock_attachments(db: AsyncSession, owner: UUID, parent: str):
    return await db.scalars(
        select(Resource).where(Resource.owner == owner, Resource.parent == parent).with_for_update()
    )
