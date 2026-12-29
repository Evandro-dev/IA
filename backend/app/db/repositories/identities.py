from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Account, ExternalIdentity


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
