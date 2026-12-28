from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Account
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
