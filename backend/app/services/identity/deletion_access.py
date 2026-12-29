from app.core.principal import Principal
from app.core.rate_limit import throttle
from app.core.runtime import Runtime
from app.core.security import digest
from app.db.repositories import accounts
from app.schemas.identity.auth import Login
from app.services.identity.credentials import verify_secret
from app.services.identity.deletion import cancel_locked, last_admin
from app.services.identity.login import login_key
from app.services.identity.sessions import unauthorized


async def consequences(rt: Runtime, user: Principal):
    async with rt.db() as db:
        account = await accounts.get_account(db, user.id)
        if not account:
            raise unauthorized()
        return {"days": rt.cfg.deletion_days, "last_admin": await last_admin(db, account)}


async def cancel_deletion(body: Login, rt: Runtime, source_key: str):
    await throttle(rt, "cancel:" + source_key, 10, 300)
    key = login_key(body)
    await throttle(rt, "cancel-login:" + digest(key), 5, 300)
    async with rt.db() as db:
        snapshot = await accounts.by_login(db, key)
    if not await verify_secret(snapshot, body.password.get_secret_value()) or not snapshot:
        raise unauthorized()
    async with rt.db.begin() as db:
        account = await accounts.get_account(db, snapshot.id, lock=True)
        if (
            not account
            or account.security_version != snapshot.security_version
            or account.password_hash != snapshot.password_hash
        ):
            raise unauthorized()
        await cancel_locked(db, account)
