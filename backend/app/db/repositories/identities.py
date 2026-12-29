from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Account, ExternalIdentity, Session


async def for_owner(db: AsyncSession, owner: UUID):
    return await db.scalars(select(ExternalIdentity).where(ExternalIdentity.account_id == owner))


async def lock_subject(db: AsyncSession, provider: str, issuer: str, subject: str):
    return await db.scalar(
        select(Account)
        .join(ExternalIdentity)
        .where(
            ExternalIdentity.provider == provider,
            ExternalIdentity.issuer == issuer,
            ExternalIdentity.subject == subject,
        )
        .with_for_update()
    )


def subject_query(issuer: str, provider: str, subject: str):
    query = select(ExternalIdentity).where(
        ExternalIdentity.issuer == issuer,
        ExternalIdentity.subject == subject,
        ExternalIdentity.provider == provider,
    )
    return query


async def subject_owner(db: AsyncSession, issuer: str, provider: str, subject: str):
    return await db.scalar(
        subject_query(issuer, provider, subject).with_only_columns(ExternalIdentity.account_id)
    )


async def lock_identity(db: AsyncSession, issuer: str, provider: str, subject: str):
    return await db.scalar(subject_query(issuer, provider, subject).with_for_update())


async def lock_link(db: AsyncSession, key: UUID, owner: UUID):
    return await db.scalar(
        select(ExternalIdentity)
        .where(ExternalIdentity.id == key, ExternalIdentity.account_id == owner)
        .with_for_update()
    )


async def count_remaining(db: AsyncSession, owner: UUID, key: UUID):
    return await db.scalar(
        select(func.count())
        .select_from(ExternalIdentity)
        .where(ExternalIdentity.account_id == owner, ExternalIdentity.id != key)
    )


async def revoke_provider(db: AsyncSession, owner: UUID, provider: str):
    return await db.execute(
        delete(Session).where(Session.owner == owner, Session.method == provider)
    )


async def lock_for_reauth(db: AsyncSession, issuer: str, provider: str, subject: str, owner: UUID):
    return await db.scalar(
        select(ExternalIdentity)
        .where(
            ExternalIdentity.issuer == issuer,
            ExternalIdentity.subject == subject,
            ExternalIdentity.provider == provider,
            ExternalIdentity.account_id == owner,
        )
        .with_for_update()
    )


def add_external_identity(db: AsyncSession, row: ExternalIdentity) -> None:
    db.add(row)


async def remove_external_identity(db: AsyncSession, row: ExternalIdentity) -> None:
    await db.delete(row)
