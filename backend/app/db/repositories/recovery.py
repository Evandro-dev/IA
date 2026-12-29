from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Account, Email, RecoveryEmail


async def destination(db: AsyncSession, key: str):
    return await db.execute(
        select(Account, Email, RecoveryEmail)
        .join(Email, Email.account_id == Account.id)
        .outerjoin(RecoveryEmail, RecoveryEmail.account_id == Account.id)
        .where(Email.comparison_key == key, Account.status == "active")
    )
