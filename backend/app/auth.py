import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Request, Security
from fastapi.security import APIKeyCookie
from sqlalchemy import update

from app.domain.contracts import Fault, Identity
from app.infra.models import Session
from app.infra.resources import RT, Runtime
from app.services.identity.credentials import hasher
from app.services.identity.sessions import digest, identity, lookup, unauthorized

__all__ = ["Principal", "User", "hasher", "require_admin", "throttle"]
COOKIE = "ia_session"
WINDOW = """local n = redis.call('INCR',KEYS[1])
if n==1 then redis.call('EXPIRE',KEYS[1],ARGV[1]) end
return n"""


@dataclass(frozen=True)
class Principal:
    id: UUID
    session: UUID
    identity: Identity


async def throttle(rt: Runtime, key: str, limit: int, seconds: int = 60):
    count = await rt.redis.eval(WINDOW, 1, f"ia:v1:limit:{key}", str(seconds))
    if int(count) > limit:
        raise Fault(429, "rate_limit", "Aguarde antes de tentar novamente.")


session_cookie = APIKeyCookie(name=COOKIE, auto_error=False)


async def principal(
    request: Request, rt: RT, token: Annotated[str | None, Security(session_cookie)]
) -> Principal:
    if not token:
        raise unauthorized()
    async with rt.db.begin() as db:
        row = (await db.execute(lookup(rt.cfg).where(Session.digest == digest(token)))).first()
        if not row:
            raise unauthorized()
        account, session = row
        writing = request.method not in {"GET", "HEAD", "OPTIONS"}
        if writing and not secrets.compare_digest(
            session.csrf.encode(), request.headers.get("X-CSRF-Token", "").encode()
        ):
            raise Fault(403, "csrf", "Sessão inválida. Atualize a página.")
        now = datetime.now(UTC)
        if (
            session.last_seen_at
            and (writing or request.headers.get("X-IA-Activity") == "1")
            and session.last_seen_at <= now - timedelta(minutes=5)
        ):
            await db.execute(
                update(Session)
                .where(Session.id == session.id, Session.last_seen_at == session.last_seen_at)
                .values(last_seen_at=now)
            )
        user = Principal(account.id, session.id, await identity(db, account, session))
    await throttle(rt, f"user:{user.id}", 120)
    return user


User = Annotated[Principal, Depends(principal)]


def require_admin(user: User):
    if not user.identity.admin:
        raise Fault(403, "admin", "Acesso restrito.")
