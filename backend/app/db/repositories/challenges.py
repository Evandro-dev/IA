from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Challenge, Outbox, PendingSignup


async def lock_destination(db: AsyncSession, key: str, purpose: str):
    # Serialize exchange and delivery, including the creation of replacement grants.
    await db.execute(
        select(func.pg_advisory_xact_lock(func.hashtextextended(key + ":" + purpose, 0)))
    )


async def pending(db: AsyncSession, key: UUID | None):
    return await db.get(PendingSignup, key)


async def lock_intent(db: AsyncSession, key: UUID):
    return await db.get(Challenge, key, with_for_update=True)


async def invalidate_previous(db: AsyncSession, job: Outbox, key: str, now: datetime):
    return await db.execute(
        update(Challenge)
        .where(
            Challenge.destination == key,
            Challenge.account_id == job.account_id,
            Challenge.purpose.in_([job.purpose, "grant." + job.purpose]),
            Challenge.consumed_at.is_(None),
            Challenge.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )


async def destination(db: AsyncSession, purpose: str, token_hash: str):
    return await db.scalar(
        select(Challenge.destination).where(
            Challenge.purpose == purpose, Challenge.token_digest == token_hash
        )
    )


async def consume(db: AsyncSession, purpose: str, token_hash: str, now: datetime):
    return await db.scalar(
        update(Challenge)
        .where(
            Challenge.purpose == purpose,
            Challenge.token_digest == token_hash,
            Challenge.consumed_at.is_(None),
            Challenge.revoked_at.is_(None),
            Challenge.expires_at > func.clock_timestamp(),
        )
        .values(consumed_at=now)
        .returning(Challenge)
    )


async def lock_grant(db: AsyncSession, purpose: str, token_hash: str, csrf_hash: str):
    return await db.scalar(
        select(Challenge)
        .where(
            Challenge.purpose == "grant." + purpose,
            Challenge.token_digest == token_hash,
            Challenge.csrf_digest == csrf_hash,
            Challenge.revoked_at.is_(None),
            Challenge.expires_at > func.clock_timestamp(),
        )
        .with_for_update()
    )


async def revoke_for_reset(db: AsyncSession, owner: UUID, now: datetime):
    return await db.execute(
        update(Challenge)
        .where(Challenge.account_id == owner, Challenge.consumed_at.is_(None))
        .values(revoked_at=now)
    )


def add_challenge(db: AsyncSession, row: Challenge) -> None:
    db.add(row)
