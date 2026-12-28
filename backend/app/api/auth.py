from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Request, Response, Security
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import COOKIE, User, principal, session_cookie, throttle
from app.core.dependencies import RT
from app.core.runtime import Runtime
from app.db.models import Account, Audit, Email, Session
from app.domain.exceptions import Fault
from app.domain.identity import address
from app.schemas.identity.auth import Identity, Login
from app.services.identity.credentials import matches, upgraded_hash
from app.services.identity.sessions import digest, issue, unauthorized

router = APIRouter(prefix="/auth", tags=["auth"])


def cookie(rt: Runtime, response: Response, token: str, view: Identity):
    assert view.expires_at
    response.set_cookie(
        COOKIE,
        token,
        httponly=True,
        secure=rt.cfg.work_mode == "production" or rt.cfg.public_origin.startswith("https://"),
        samesite="strict",
        max_age=max(0, int((view.expires_at - datetime.now(UTC)).total_seconds())),
    )


def clear(rt: Runtime, response: Response):
    response.delete_cookie(
        COOKIE,
        secure=rt.cfg.work_mode == "production" or rt.cfg.public_origin.startswith("https://"),
        httponly=True,
        samesite="strict",
    )


def source(request: Request):
    return digest(request.client.host if request.client else "local")


def login_query(payload: Login):
    key = (payload.identifier or payload.username or "").strip().lower()
    if "@" in key:
        try:
            key = address(key).lower()
        except Fault:
            raise unauthorized() from None
        query = select(Account).join(Email).where(Email.comparison_key == key)
    else:
        query = select(Account).where(func.lower(Account.username) == key)
    return key, query


async def verify_login(payload: Login, request: Request, rt: Runtime):
    await throttle(rt, "login:" + source(request), 10)
    key, query = login_query(payload)
    failures = "ia:v1:login:failed:" + digest(key)
    if int(await rt.redis.get(failures) or 0) >= 5:
        await throttle(rt, "slow:" + digest(key), 1)
    async with rt.db() as db:
        snapshot = await db.scalar(query)
    if not await matches(snapshot, payload.password.get_secret_value()) or not snapshot:
        async with rt.redis.pipeline() as pipe:
            await pipe.incr(failures).expire(failures, 900, nx=True).execute()
        raise unauthorized()
    replacement = await upgraded_hash(snapshot, payload.password.get_secret_value())
    return snapshot, replacement


async def locked_login(db: AsyncSession, snapshot: Account, replacement: str | None):
    a = await db.get(Account, snapshot.id, with_for_update=True)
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


@router.post("/login")
async def login(payload: Login, request: Request, response: Response, rt: RT) -> Identity:
    snapshot, replacement = await verify_login(payload, request, rt)
    async with rt.db.begin() as db:
        a = await locked_login(db, snapshot, replacement)
        view, token = await issue(
            db, rt.cfg, a, request.headers.get("user-agent", ""), request.cookies.get(COOKIE)
        )
    cookie(rt, response, token, view)
    return view


@router.get("/session")
async def current(
    request: Request,
    rt: RT,
    token: Annotated[str | None, Security(session_cookie)],
    optional: bool = False,
) -> Identity | None:
    try:
        return (await principal(request, rt, token)).identity
    except Fault as exc:
        # Browser bootstrap can see a cookie from a revoked or idle session.
        if optional and exc.status == 401:
            return None
        raise


@router.delete("/session", status_code=204)
async def logout(response: Response, user: User, rt: RT):
    async with rt.db.begin() as db:
        await db.execute(
            delete(Session).where(Session.id == user.session, Session.owner == user.id)
        )
        db.add(Audit(owner=user.id, target=user.session, event="logout"))
    clear(rt, response)
