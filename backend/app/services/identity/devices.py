from datetime import timedelta
from uuid import UUID

import app.db.repositories.sessions as store
from app.core.principal import Principal
from app.core.runtime import Runtime
from app.db.repositories.audit import record
from app.domain.exceptions import missing
from app.services.identity.sessions import locked, require_recent, unauthorized

SECURITY_EVENTS = {
    "login",
    "logout",
    "password.reset",
    "password.changed",
    "session.revoked",
    "sessions.revoked",
    "sessions.others_revoked",
    "session.client_changed",
    "identity.linked",
    "identity.unlinked",
    "username.changed",
    "reauth.sessions",
    "reauth.username",
    "reauth.identity",
    "reauth.deletion",
}


async def security_events(rt: Runtime, user: Principal):
    async with rt.db() as db:
        rows = await store.security_events(db, user.id, SECURITY_EVENTS)
        return [{"event": event, "created_at": created_at} for event, created_at in rows]


async def devices(rt: Runtime, user: Principal):
    async with rt.db() as db:
        rows = await store.list_active(db, rt.cfg, user.id, user.session)
        return [
            {
                "id": s.id,
                "current": s.id == user.session,
                "client": s.client_label or "Sessão anterior",
                "created_at": s.created_at,
                "last_seen_at": s.last_seen_at,
                "expires_at": s.expires_at,
                "method": s.method,
                "idle_expires_at": (s.last_seen_at or s.created_at)
                + timedelta(minutes=rt.cfg.session_idle_minutes),
                "authenticated_at": s.authenticated_at,
            }
            for _, s in rows
        ]


async def revoke(id: UUID, rt: Runtime, user: Principal):
    async with rt.db.begin() as db:
        _, current = await locked(db, rt.cfg, user.id, user.session)
        if current.csrf != user.identity.csrf:
            raise unauthorized()
        if not await store.revoke(db, id, user.id):
            raise missing()
        record(db, owner=user.id, target=id, event="session.revoked")


async def revoke_all(rt: Runtime, user: Principal, keep_current: bool = False):
    async with rt.db.begin() as db:
        a, s = await locked(db, rt.cfg, user.id, user.session)
        if s.csrf != user.identity.csrf:
            raise unauthorized()
        require_recent(s, "sessions")
        a.security_version += 1
        if keep_current:
            s.security_version = a.security_version
            s.reauth_until = s.reauth_purpose = None
        await store.revoke_all(db, user.id, user.session if keep_current else None)
        event = "sessions.others_revoked" if keep_current else "sessions.revoked"
        record(db, owner=user.id, target=user.id, event=event)
