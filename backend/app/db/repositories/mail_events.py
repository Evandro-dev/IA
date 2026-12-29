from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Attempt, MailEvent, Outbox


async def insert_event(db: AsyncSession, outbox_id: UUID, provider: str, event_id: str, state: str):
    statement = (
        insert(MailEvent)
        .values(
            outbox_id=outbox_id,
            provider=provider,
            event_id=event_id,
            state=state,
        )
        .on_conflict_do_nothing(index_elements=["provider", "event_id"])
        .returning(MailEvent.id)
    )
    return await db.scalar(statement)


async def metrics(db: AsyncSession):
    states = await db.execute(select(Outbox.state, func.count()).group_by(Outbox.state))
    oldest = await db.scalar(
        select(func.min(Outbox.created_at)).where(
            Outbox.state.in_(["queued", "claimed", "retry_scheduled", "sending"])
        )
    )
    latency = await db.scalar(select(func.avg(Attempt.latency_ms)))
    return states, oldest, latency


async def lock_message(db: AsyncSession, intent: UUID):
    return await db.get(Outbox, intent, with_for_update=True)


async def existing(db: AsyncSession, message_id: str, provider: str):
    return await db.scalar(
        select(Outbox.id).where(Outbox.external_id == message_id, Outbox.provider == provider)
    )
