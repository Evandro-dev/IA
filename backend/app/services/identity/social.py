from uuid import UUID

import app.db.repositories.identities as store
from app.core.principal import Principal
from app.core.runtime import Runtime
from app.core.security import digest
from app.db.repositories.sessions import by_token
from app.domain.exceptions import Fault
from app.services.identity.deletion import cancel_locked
from app.services.identity.sessions import locked, require_recent


def denied():
    return Fault(
        403,
        "identity",
        "Não foi possível confirmar a operação. Recomece pelo seu método de acesso.",
    )


async def signed_in(rt: Runtime, token: str):
    async with rt.db() as db:
        return await by_token(db, rt.cfg, digest(token)) is not None


async def methods(rt: Runtime, owner: UUID):
    async with rt.db() as db:
        result = await store.for_owner(db, owner)
        return [
            {"id": r.id, "provider": r.provider, "last_used_at": r.last_used_at} for r in result
        ]


async def prove_session(rt: Runtime, u: Principal, action: str, name: str):
    async with rt.db() as db:
        _, s = await locked(db, rt.cfg, u.id, u.session)
        if action == "link":
            require_recent(s, "identity")
        if action in ("verify_username", "verify_sessions") and name != s.method:
            raise denied()
        sid = str(s.id)
        proof = digest(s.csrf)
    return sid, proof


async def cancel_deletion(rt: Runtime, provider: str, issuer: str, subject: str):
    async with rt.db.begin() as db:
        account = await store.lock_subject(db, provider, issuer, subject)
        if not account:
            raise denied()
        await cancel_locked(db, account)
