from datetime import UTC, datetime

from app.core.runtime import Runtime
from app.db.models import Account
from app.db.repositories.accounts import add_account


async def provision(rt: Runtime, username: str, encoded: str, admin: bool):
    async with rt.db.begin() as db:
        add_account(
            db,
            Account(
                username=username.lower(),
                password_hash=encoded,
                password_policy="nfc",
                password_changed_at=datetime.now(UTC),
                admin=admin,
            ),
        )
