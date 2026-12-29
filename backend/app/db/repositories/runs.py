from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Audit, Conversation, Resource, Run


async def by_request(db: AsyncSession, owner: UUID, request_id: UUID):
    return await db.scalar(select(Run).where(Run.owner == owner, Run.request_id == request_id))


async def removed_at(db: AsyncSession, conversation_id: UUID):
    return await db.scalar(
        select(Conversation.removed_at).where(Conversation.id == conversation_id)
    )


async def usage(db: AsyncSession, owner: UUID):
    return await db.execute(
        select(
            Run.id,
            Run.created_at,
            Run.status,
            Run.model,
            Run.provider,
            Run.input_tokens,
            Run.output_tokens,
            Run.cached_tokens,
            Run.estimated_microusd,
        )
        .where(Run.owner == owner)
        .order_by(Run.created_at.desc())
        .limit(100)
    )


async def track_resource(
    db: AsyncSession,
    owner: UUID,
    conversation_id: UUID,
    kind: str,
    remote: str,
    name: str,
    parent: str | None,
):
    statement = insert(Resource).values(
        owner=owner,
        conversation_id=conversation_id,
        kind=kind,
        remote=remote,
        name=name[:180],
        parent=parent,
        mime="application/octet-stream",
        size=0,
    )
    resource = await db.scalar(statement.on_conflict_do_nothing().returning(Resource.id))
    return resource


async def deleted_request(db: AsyncSession, owner: UUID, request_id: UUID):
    return await db.scalar(
        select(Audit.id).where(
            Audit.owner == owner,
            Audit.target == request_id,
            Audit.event == "request.deleted",
        )
    )


async def existing_request(db: AsyncSession, owner: UUID, request_id: UUID):
    return await db.scalar(select(Run.id).where(Run.owner == owner, Run.request_id == request_id))


async def lock_conversation(db: AsyncSession, run: Run):
    return await db.scalar(
        select(Conversation)
        .where(Conversation.id == run.conversation_id, Conversation.owner == run.owner)
        .with_for_update()
    )


async def tracked_resource(db: AsyncSession, owner: UUID, chat_id: UUID, kind: str, remote: str):
    return await db.scalar(
        select(Resource.id).where(
            Resource.owner == owner,
            Resource.conversation_id == chat_id,
            Resource.kind == kind,
            Resource.remote == remote,
        )
    )


def add_run(db: AsyncSession, row: Run) -> None:
    db.add(row)
