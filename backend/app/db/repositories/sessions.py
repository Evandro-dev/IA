from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.db.models import Account, Audit, Session


def active(cfg: Settings):
    return (
        Session.expires_at > func.clock_timestamp(),
        Account.status == "active",
        Session.security_version == Account.security_version,
        func.coalesce(Session.last_seen_at, Session.created_at)
        > func.clock_timestamp() - timedelta(minutes=cfg.session_idle_minutes),
    )


def lookup(cfg: Settings):
    return select(Account, Session).join(Session, Session.owner == Account.id).where(*active(cfg))


async def revoke_all(db: AsyncSession, owner: UUID, keep: UUID | None = None):
    target = delete(Session).where(Session.owner == owner)
    if keep is not None:
        target = target.where(Session.id != keep)
    await db.execute(target)


async def by_token(db: AsyncSession, cfg: Settings, token_hash: str):
    return (await db.execute(lookup(cfg).where(Session.digest == token_hash))).first()


async def lock_active(db: AsyncSession, cfg: Settings, owner: UUID, sid: UUID):
    return (
        await db.execute(
            lookup(cfg).where(Account.id == owner, Session.id == sid).with_for_update()
        )
    ).first()


async def security_events(db: AsyncSession, owner: UUID, events: set[str]):
    return await db.execute(
        select(Audit.event, Audit.created_at)
        .where(Audit.owner == owner, Audit.event.in_(events))
        .order_by(Audit.created_at.desc(), Audit.id.desc())
        .limit(25)
    )


async def list_active(db: AsyncSession, cfg: Settings, owner: UUID, sid: UUID):
    return await db.execute(
        lookup(cfg)
        .where(Account.id == owner)
        .order_by((Session.id == sid).desc(), Session.created_at.desc())
    )


async def revoke(db: AsyncSession, id: UUID, owner: UUID):
    return await db.scalar(
        delete(Session).where(Session.id == id, Session.owner == owner).returning(Session.id)
    )


async def revoke_token(db: AsyncSession, sid: UUID, token_hash: str):
    return await db.scalar(
        delete(Session).where(Session.id == sid, Session.digest == token_hash).returning(Session.id)
    )


async def touch(db: AsyncSession, sid: UUID, prior: datetime | None, now: datetime):
    await db.execute(
        update(Session)
        .where(Session.id == sid, Session.last_seen_at == prior)
        .values(last_seen_at=now)
    )


async def lock_previous(db: AsyncSession, token_hash: str, owner: UUID):
    return await db.scalar(
        select(Session)
        .where(Session.digest == token_hash, Session.owner == owner)
        .with_for_update()
    )


def add_session(db: AsyncSession, row: Session) -> None:
    db.add(row)


async def remove_session(db: AsyncSession, row: Session) -> None:
    await db.delete(row)
