from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Acceptance, Challenge, Outbox, PendingSignup


async def bind_proofs(db: AsyncSession, pending_id: UUID, account_id: UUID):
    for record in (Challenge, Outbox):
        await db.execute(
            update(record)
            .where(record.parent_id == pending_id, record.account_id.is_(None))
            .values(account_id=account_id)
        )


async def lock_browser(db: AsyncSession, browser_hash: str):
    return await db.scalar(
        select(PendingSignup)
        .where(
            PendingSignup.browser_digest == browser_hash,
            PendingSignup.expires_at > func.clock_timestamp(),
        )
        .with_for_update()
    )


async def lock_pending(db: AsyncSession, parent: UUID | None, browser_hash: str):
    return await db.scalar(
        select(PendingSignup)
        .where(
            PendingSignup.id == parent,
            PendingSignup.browser_digest == browser_hash,
            PendingSignup.expires_at > func.clock_timestamp(),
        )
        .with_for_update()
    )


def add_acceptance(db: AsyncSession, row: Acceptance) -> None:
    db.add(row)


def add_pending_signup(db: AsyncSession, row: PendingSignup) -> None:
    db.add(row)


async def remove_pending_signup(db: AsyncSession, row: PendingSignup) -> None:
    await db.delete(row)
