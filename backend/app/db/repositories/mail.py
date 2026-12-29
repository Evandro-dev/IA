from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Account, Attempt, Challenge, Outbox, PendingSignup

WAITING = ("queued", "retry_scheduled")

STALE = timedelta(minutes=3)


async def sweep(db: AsyncSession, now: datetime, cutoff: datetime):
    await db.execute(
        update(Outbox)
        .where(Outbox.state == "claimed", Outbox.claimed_at < now - STALE)
        .values(state="queued", claimed_at=None)
    )
    stale = await db.scalars(
        update(Outbox)
        .where(Outbox.state == "sending", Outbox.claimed_at < now - STALE)
        .values(state="uncertain", failure="worker_timeout")
        .returning(Outbox.id)
    )
    await db.execute(
        update(Attempt)
        .where(Attempt.outbox_id.in_(list(stale)), Attempt.state == "sending")
        .values(state="uncertain", error="worker_timeout")
    )
    await db.execute(
        update(Outbox)
        .where(Outbox.state.in_(WAITING), Outbox.expires_at <= now)
        .values(state="expired")
    )
    await db.execute(delete(PendingSignup).where(PendingSignup.expires_at <= now))
    await db.execute(
        delete(Outbox).where(
            Outbox.expires_at < cutoff,
            Outbox.state.in_(["accepted", "delivered", "expired", "cancelled", "failed_permanent"]),
        )
    )
    await db.execute(delete(Challenge).where(Challenge.expires_at < cutoff))


async def lock_next(db: AsyncSession, provider: str):
    return await db.scalar(
        select(Outbox)
        .where(
            Outbox.state.in_(WAITING),
            Outbox.available_at <= func.clock_timestamp(),
            (Outbox.provider.is_(None)) | (Outbox.provider == provider),
        )
        .order_by(Outbox.available_at, Outbox.created_at, Outbox.id)
        .limit(1)
        .with_for_update(skip_locked=True)
    )


async def lock_claim(db: AsyncSession, key: UUID, stamp: datetime):
    return await db.scalar(
        select(Outbox)
        .where(Outbox.id == key, Outbox.state == "claimed", Outbox.claimed_at == stamp)
        .with_for_update()
    )


async def finish(
    db: AsyncSession,
    key: UUID,
    stamp: datetime,
    state: str,
    error: str | None,
    external_id: str | None,
    due: datetime,
    available_at: datetime,
):
    return await db.scalar(
        update(Outbox)
        .where(Outbox.id == key, Outbox.state == "sending", Outbox.claimed_at == stamp)
        .values(
            state=state,
            failure=error,
            external_id=external_id,
            available_at=due if state == "retry_scheduled" else available_at,
        )
        .returning(Outbox.id)
    )


async def finish_attempt(
    db: AsyncSession, attempt_id: UUID, state: str, error: str | None, latency: int
):
    return await db.execute(
        update(Attempt)
        .where(Attempt.id == attempt_id)
        .values(state=state, error=error, latency_ms=latency)
    )


async def insert_intent(
    db: AsyncSession,
    key: UUID,
    destination: str,
    purpose: str,
    version: str,
    state: str,
    parent: UUID | None,
    account: Account | None,
    expires_at: datetime,
):
    stmt = (
        insert(Outbox)
        .values(
            id=key,
            address=destination,
            purpose=purpose,
            template_version=version,
            state=state,
            parent_id=parent,
            account_id=account.id if account else None,
            security_version=account.security_version if account else None,
            expires_at=expires_at,
        )
        .on_conflict_do_nothing(index_elements=[Outbox.id])
        .returning(Outbox.id)
    )
    return await db.scalar(stmt)


async def by_id(db: AsyncSession, key: UUID):
    return await db.get(Outbox, key)


def add_attempt(db: AsyncSession, row: Attempt) -> None:
    db.add(row)
