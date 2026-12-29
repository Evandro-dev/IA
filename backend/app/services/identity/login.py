from sqlalchemy.ext.asyncio import AsyncSession

from app.core.principal import Principal
from app.core.rate_limit import throttle
from app.core.runtime import Runtime
from app.core.security import digest
from app.db.models import Account
from app.db.repositories import accounts, sessions
from app.db.repositories.audit import record
from app.domain.exceptions import Fault
from app.domain.identity import address
from app.schemas.identity.auth import Login
from app.services.identity.credentials import matches, upgraded_hash
from app.services.identity.sessions import issue, unauthorized


def login_key(payload: Login):
    key = (payload.identifier or payload.username or "").strip().lower()
    if "@" in key:
        try:
            key = address(key).lower()
        except Fault:
            raise unauthorized() from None
    return key


async def verify_login(payload: Login, source_key: str, rt: Runtime):
    await throttle(rt, "login:" + source_key, 10)
    key = login_key(payload)
    failures = "ia:v1:login:failed:" + digest(key)
    if int(await rt.redis.get(failures) or 0) >= 5:
        await throttle(rt, "slow:" + digest(key), 1)
    async with rt.db() as db:
        snapshot = await accounts.by_login(db, key)
    if not await matches(snapshot, payload.password.get_secret_value()) or not snapshot:
        async with rt.redis.pipeline() as pipe:
            await pipe.incr(failures).expire(failures, 900, nx=True).execute()
        raise unauthorized()
    replacement = await upgraded_hash(snapshot, payload.password.get_secret_value())
    return snapshot, replacement


async def locked_login(db: AsyncSession, snapshot: Account, replacement: str | None):
    a = await accounts.get_account(db, snapshot.id, lock=True)
    if (
        not a
        or a.status != "active"
        or a.security_version != snapshot.security_version
        or a.password_hash != snapshot.password_hash
    ):
        raise unauthorized()
    if replacement:
        a.password_hash = replacement
    return a


async def login(rt: Runtime, payload: Login, source_key: str, agent: str, previous: str | None):
    snapshot, replacement = await verify_login(payload, source_key, rt)
    async with rt.db.begin() as db:
        a = await locked_login(db, snapshot, replacement)
        view, token = await issue(db, rt.cfg, a, agent, previous)
    return view, token


async def logout(rt: Runtime, user: Principal):
    async with rt.db.begin() as db:
        await sessions.revoke(db, user.session, user.id)
        record(db, owner=user.id, target=user.session, event="logout")
