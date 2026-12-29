from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Resource
from app.db.repositories.ownership import visible_resources
from app.db.repositories.storage import available_local


async def list_files(db: AsyncSession, owner: UUID, conversation_id: UUID | None):
    return await db.scalars(
        select(Resource)
        .where(
            Resource.owner == owner,
            Resource.kind.in_(["file", "artifact", "image"]),
            Resource.conversation_id == conversation_id,
            Resource.deleting.is_(False),
            available_local(),
            visible_resources(),
        )
        .order_by(Resource.created_at.desc())
        .limit(100)
    )


async def kept_copy(db: AsyncSession, owner: UUID, digest: str, project_id: UUID | None):
    return await db.scalar(
        select(Resource).where(
            Resource.owner == owner,
            Resource.digest == digest,
            Resource.saved.is_(True),
            Resource.project_id == project_id,
            Resource.deleting.is_(False),
            available_local(),
            visible_resources(),
        )
    )


async def lock_transfer(db: AsyncSession, file_id: UUID, owner: UUID):
    return await db.scalar(
        select(Resource).where(Resource.id == file_id, Resource.owner == owner).with_for_update()
    )


def add_resource(db: AsyncSession, row: Resource) -> None:
    db.add(row)


async def remove_resource(db: AsyncSession, row: Resource) -> None:
    await db.delete(row)
