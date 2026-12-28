from app.core.principal import Principal
from app.core.runtime import Runtime
from app.db.repositories.accounts import require_account, save_preferences
from app.db.repositories.audit import record
from app.schemas.identity.preferences import Preferences


async def settings(rt: Runtime, user: Principal) -> Preferences:
    async with rt.db() as db:
        row = await require_account(db, user.id)
        return Preferences.model_validate({"mode": row.preferences.get("mode", "auto")})


async def update(rt: Runtime, user: Principal, body: Preferences) -> Preferences:
    async with rt.db.begin() as db:
        row = await require_account(db, user.id, lock=True)
        save_preferences(row, body.model_dump())
        record(db, user.id, user.id, "settings.updated")
        return body
