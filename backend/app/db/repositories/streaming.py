from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.db.models import Account, Conversation, Session
from app.db.repositories.sessions import active


async def active_session(db: AsyncSession, sid: UUID, owner: UUID, cfg: Settings):
    return await db.scalar(
        select(Session.id)
        .join(Account, Session.owner == Account.id)
        .where(Session.id == sid, Session.owner == owner, *active(cfg))
    )


async def visible_conversation(db: AsyncSession, id: UUID, owner: UUID):
    return await db.scalar(
        select(Conversation.id).where(
            Conversation.id == id,
            Conversation.owner == owner,
            Conversation.removed_at.is_(None),
        )
    )
