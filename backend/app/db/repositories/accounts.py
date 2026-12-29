from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Account, Email, Profile, RecoveryEmail
from app.domain.exceptions import missing


async def get_account(db: AsyncSession, account_id: UUID, *, lock: bool = False):
    return await db.get(Account, account_id, with_for_update=True if lock else None)


async def require_account(db: AsyncSession, account_id: UUID, *, lock: bool = False) -> Account:
    account = await get_account(db, account_id, lock=lock)
    if account is None:
        raise missing()
    return account


def save_preferences(account: Account, changes: dict[str, object]):
    account.preferences = {**account.preferences, **changes}
    account.preferences_version += 1


async def profile(db: AsyncSession, owner: UUID, *, lock: bool = False):
    return await db.get(Profile, owner, with_for_update=True if lock else None)


async def email(db: AsyncSession, owner: UUID, *, lock: bool = False):
    return await db.get(Email, owner, with_for_update=True if lock else None)


async def recovery_email(db: AsyncSession, owner: UUID, *, lock: bool = False):
    return await db.get(RecoveryEmail, owner, with_for_update=True if lock else None)


async def email_owner(db: AsyncSession, key: str):
    return await db.scalar(select(Email.account_id).where(Email.comparison_key == key))
