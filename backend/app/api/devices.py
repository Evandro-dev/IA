from datetime import timedelta
from uuid import UUID

from fastapi import APIRouter, Response
from sqlalchemy import delete, select

from app.api.auth import clear
from app.auth import User
from app.core.dependencies import RT
from app.domain.contracts import missing
from app.infra.models import Account, Audit, Session
from app.services.identity.sessions import locked, lookup, require_recent, unauthorized

router = APIRouter(tags=["account"])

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


@router.get("/me/security-events")
async def security_events(rt: RT, user: User):
    async with rt.db() as db:
        rows = await db.execute(
            select(Audit.event, Audit.created_at)
            .where(Audit.owner == user.id, Audit.event.in_(SECURITY_EVENTS))
            .order_by(Audit.created_at.desc(), Audit.id.desc())
            .limit(25)
        )
        return [{"event": event, "created_at": created_at} for event, created_at in rows]


@router.get("/me/sessions")
async def devices(rt: RT, user: User):
    async with rt.db() as db:
        rows = await db.execute(
            lookup(rt.cfg)
            .where(Account.id == user.id)
            .order_by((Session.id == user.session).desc(), Session.created_at.desc())
        )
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


@router.delete("/me/sessions/{id}", status_code=204)
async def revoke(id: UUID, rt: RT, user: User, response: Response):
    async with rt.db.begin() as db:
        _, current = await locked(db, rt.cfg, user.id, user.session)
        if current.csrf != user.identity.csrf:
            raise unauthorized()
        if not await db.scalar(
            delete(Session).where(Session.id == id, Session.owner == user.id).returning(Session.id)
        ):
            raise missing()
        db.add(Audit(owner=user.id, target=id, event="session.revoked"))
    if id == user.session:
        clear(rt, response)


@router.delete("/me/sessions", status_code=204)
async def revoke_all(rt: RT, user: User, response: Response, keep_current: bool = False):
    async with rt.db.begin() as db:
        a, s = await locked(db, rt.cfg, user.id, user.session)
        if s.csrf != user.identity.csrf:
            raise unauthorized()
        require_recent(s, "sessions")
        a.security_version += 1
        target = delete(Session).where(Session.owner == user.id)
        if keep_current:
            target = target.where(Session.id != user.session)
            s.security_version = a.security_version
            s.reauth_until = s.reauth_purpose = None
        await db.execute(target)
        event = "sessions.others_revoked" if keep_current else "sessions.revoked"
        db.add(Audit(owner=user.id, target=user.id, event=event))
    if not keep_current:
        clear(rt, response)
