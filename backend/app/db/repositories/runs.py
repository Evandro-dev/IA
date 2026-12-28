from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Conversation, Run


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
