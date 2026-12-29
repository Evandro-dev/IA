from datetime import UTC, datetime, timedelta

from app.core.principal import Principal
from app.core.rate_limit import throttle
from app.core.runtime import Runtime
from app.core.security import check_csrf
from app.db.repositories import sessions as store
from app.db.repositories.audit import record
from app.services.identity.sessions import changed_client, digest, identity, unauthorized


async def authenticate(
    rt: Runtime, token: str | None, *, writing: bool, activity: bool, csrf: str, agent: str
) -> Principal:
    if not token:
        raise unauthorized()
    async with rt.db.begin() as db:
        row = await store.by_token(db, rt.cfg, digest(token))
        if not row:
            raise unauthorized()
        account, session = row
        if writing:
            check_csrf(session.csrf, csrf)
        if changed_client(session.client_label, agent):
            # Revoke only the exact cookie presented. A concurrently rotated token is independent.
            revoked = await store.revoke_token(db, session.id, digest(token))
            if revoked:
                record(db, owner=account.id, target=revoked, event="session.client_changed")
                await db.commit()
            raise unauthorized()
        now = datetime.now(UTC)
        if (writing or activity) and (
            session.last_seen_at is None or session.last_seen_at <= now - timedelta(minutes=5)
        ):
            await store.touch(db, session.id, session.last_seen_at, now)
        user = Principal(account.id, session.id, await identity(db, account, session))
    await throttle(rt, f"user:{user.id}", 120)
    return user
