import json
import secrets
from typing import Literal
from uuid import UUID

from authlib.common.errors import AuthlibBaseError
from fastapi import APIRouter, Request, Response
from httpx2 import HTTPError
from joserfc.errors import JoseError
from sqlalchemy import select
from starlette.responses import RedirectResponse

from app.api.auth import cookie, source
from app.api.registration import NOTICE, bind_browser
from app.api.social_proof import (
    BIND,
    Pending,
    clear_binding,
    consume_first_access,
    denied,
    finish,
    first_access_key,
    offer_first_access,
    provider,
    state_key,
)
from app.auth import COOKIE, User, principal, throttle
from app.domain.contracts import Fault, missing
from app.domain.identity import Strict
from app.infra import oidc
from app.infra.identity_models import ExternalIdentity
from app.infra.models import Account, Session
from app.infra.resources import RT, Runtime
from app.services.identity import enrollment, federation
from app.services.identity.registration import VERSION
from app.services.identity.deletion import cancel_locked
from app.services.identity.limits import neutral_response
from app.services.identity.sessions import digest, issue, locked, lookup, require_recent

router = APIRouter(tags=["identity"])
class Start(Strict):
    action: Literal[
        "login", "link", "register", "reauthenticate", "verify_deletion", "cancel_deletion"
    ]


async def signed_in(request: Request, rt: Runtime):
    token = request.cookies.get(COOKIE)
    if not token:
        return False
    async with rt.db() as db:
        return await db.scalar(lookup(rt.cfg).where(Session.digest == digest(token))) is not None


@router.get("/me/identities")
async def methods(rt: RT, user: User):
    async with rt.db() as db:
        result = await db.scalars(
            select(ExternalIdentity).where(ExternalIdentity.account_id == user.id)
        )
        return [
            {"id": r.id, "provider": r.provider, "last_used_at": r.last_used_at} for r in result
        ]


@router.delete("/me/identities/{id}", status_code=204)
async def remove(id: UUID, rt: RT, user: User):
    await federation.unlink(rt, user.id, user.session, id)


@router.post("/auth/oauth/github/start")
async def start_github(body: Start, rt: RT, request: Request, response: Response):
    return await begin("github", body, rt, request, response)


@router.post("/auth/oidc/{name}/start")
async def start_oidc(name: str, body: Start, rt: RT, request: Request, response: Response):
    if name == "github":
        raise missing()
    return await begin(name, body, rt, request, response)


async def begin(name: str, body: Start, rt: RT, request: Request, response: Response):
    p = provider(rt, name)
    if body.action == "register" and rt.cfg.signup_mode != "public":
        raise denied()
    await throttle(rt, "oidc:" + source(request), 10)
    sid = ""
    if body.action in ("link", "reauthenticate", "verify_deletion"):
        u = await principal(request, rt, request.cookies.get(COOKIE))
        async with rt.db() as db:
            _, s = await locked(db, rt.cfg, u.id, u.session)
            if body.action == "link":
                require_recent(s, "identity")
            sid = str(s.id)
    elif await signed_in(request, rt):
        raise denied()
    verifier = secrets.token_urlsafe(48)
    state, nonce, browser = [secrets.token_urlsafe(32) for _ in range(3)]
    try:
        url = (
            rt.github.authorization(state, verifier)
            if name == "github" and rt.github
            else await oidc.authorization(
                p,
                state,
                verifier,
                nonce,
                body.action in ("reauthenticate", "verify_deletion", "cancel_deletion"),
            )
        )
    except (AuthlibBaseError, HTTPError, JoseError, TypeError, KeyError, ValueError, OSError):
        # Provider exceptions may include client credentials or query parameters.
        raise Fault(503, "provider", "Provedor temporariamente indisponível.") from None
    tx = {
        "action": body.action,
        "sid": sid,
        "nonce": nonce,
        "verifier": verifier,
        "issuer": p.issuer,
        "client": p.client_id,
    }
    await rt.redis.set(state_key(name, browser, state), json.dumps(tx), ex=300)
    response.set_cookie(BIND, browser, httponly=True, secure=True, samesite="lax", max_age=300)
    return {"url": url}


@router.get("/auth/oauth/github/callback", status_code=303)
async def callback_github(rt: RT, request: Request, state: str = "", code: str = ""):
    return await callback("github", rt, request, state, code)


@router.get("/auth/oidc/{name}/callback", status_code=303)
async def callback_oidc(
    name: str, rt: RT, request: Request, state: str = "", code: str = "", iss: str | None = None
):
    if name == "github":
        raise missing()
    return await callback(name, rt, request, state, code, iss)


async def callback(
    name: str, rt: RT, request: Request, state: str = "", code: str = "", iss: str | None = None
):
    p = provider(rt, name)
    browser = request.cookies.get(BIND, "")
    failure = RedirectResponse("/login#provider-error", 303)
    if not browser or not state:
        return failure
    value = await rt.redis.getdel(state_key(name, browser, state))
    if not value or not code or (iss and iss != p.issuer):
        return failure
    tx = json.loads(value)
    if tx["issuer"] != p.issuer or tx["client"] != p.client_id:
        return failure
    try:
        profile = (
            await rt.github.resolve(code, tx["verifier"])
            if name == "github" and rt.github
            else await oidc.resolve(p, code, tx["verifier"], tx["nonce"])
        )
    except (AuthlibBaseError, HTTPError, JoseError, TypeError, KeyError, ValueError, OSError):
        return failure
    pending = secrets.token_urlsafe(32)
    pending_tx = Pending(
        action=tx["action"],
        name=name,
        sid=tx["sid"],
        sub=profile.subject,
        issuer=p.issuer,
        client=p.client_id,
        full_name=profile.name,
        email=profile.email,
        email_verified=profile.email_verified,
    )
    if tx["action"] == "register":
        response = RedirectResponse("/register#provider-first-access", 303)
        first = await offer_first_access(rt, response, pending_tx)
        response.headers["Location"] = "/register#provider-first-access:" + first.csrf
        return response
    await rt.redis.set(
        state_key("finish", pending, ""),
        pending_tx.model_dump_json(),
        ex=90,
    )
    destination = {
        "login": "/login#provider-login",
        "verify_deletion": "/login#deletion-confirm",
        "cancel_deletion": "/login#cancel-confirm",
    }.get(tx["action"], "/login#provider-confirm")
    response = RedirectResponse(destination, 303)
    response.set_cookie(BIND, pending, secure=True, httponly=True, samesite="strict", max_age=90)
    return response


@router.post("/auth/oidc/complete")
async def complete(request: Request, response: Response, rt: RT):
    tx, p = await finish(rt, request)
    if tx["action"] in ("register", "cancel_deletion") or p.issuer != tx["issuer"]:
        raise denied()
    response.delete_cookie(BIND, httponly=True, secure=True, samesite="strict")
    if tx["sid"]:
        user = await principal(request, rt, request.cookies.get(COOKIE))
        if str(user.session) != tx["sid"]:
            raise denied()
        if tx["action"] in ("reauthenticate", "verify_deletion"):
            view, token = await federation.reauthenticate(
                rt,
                user.id,
                user.session,
                p,
                tx["sub"],
                "deletion" if tx["action"] == "verify_deletion" else "identity",
            )
            cookie(rt, response, token, view)
            return view
        await federation.link(rt, user.id, user.session, p, tx["sub"])
        return user.identity
    if await signed_in(request, rt):
        raise denied()
    result = await federation.login(rt, p, tx["sub"], request.headers.get("user-agent", ""))
    if result is None:
        pending = Pending.model_validate(tx)
        return await offer_first_access(rt, response, pending)
    view, token = result
    cookie(rt, response, token, view)
    return view


@router.post("/auth/social/first-access")
async def social_first_access(request: Request, rt: RT):
    key = first_access_key(request)
    tx, p = await consume_first_access(rt, key)
    browser = request.cookies.get(BIND, "")
    await rt.redis.set(
        state_key("finish", browser, ""),
        tx.model_dump_json(),
        ex=300,
    )
    return {
        "provider": p.name,
        "full_name": tx.full_name or "",
        "email": tx.email or "",
        "email_verified": tx.email_verified,
    }


@router.post("/auth/social/registration", status_code=202)
async def social_signup(
    body: enrollment.SocialApplication, rt: RT, request: Request, response: Response
):
    if rt.cfg.signup_mode != "public" or await signed_in(request, rt):
        raise denied()
    await throttle(rt, "start:" + source(request), 10)
    if body.version != VERSION or not body.accept_terms or not body.read_privacy:
        raise Fault(422, "documents", "Confira e aceite os documentos do piloto local.")
    tx, p = await finish(rt, request)
    if tx["sid"] or tx["action"] not in ("register", "login"):
        raise denied()
    if tx.get("email_verified") and tx.get("email"):
        if body.email.strip().lower() != tx["email"].strip().lower():
            raise Fault(422, "provider_email", "Use o e-mail verificado pelo provedor.")
        view, token = await federation.register(
            rt,
            p,
            tx["sub"],
            body.full_name,
            body.email,
            body.accept_terms,
            body.read_privacy,
            body.version,
            request.headers.get("user-agent", ""),
        )
        cookie(rt, response, token, view)
        clear_binding(response)
        response.status_code = 200
        return {"session": view}
    clear_binding(response)
    async with neutral_response("signup"):
        secret = await enrollment.begin(rt, body, (p.name, p.issuer, tx["sub"]))
    if secret:
        bind_browser(rt, response, secret)
    return NOTICE


@router.post("/auth/social/cancel-deletion", status_code=204)
async def cancel_social(request: Request, response: Response, rt: RT):
    value = await rt.redis.getdel(state_key("finish", request.cookies.get(BIND, ""), ""))
    if not value or await signed_in(request, rt):
        raise denied()
    tx = json.loads(value)
    p = provider(rt, tx["name"])
    if tx.get("client") != p.client_id:
        raise denied()
    if tx["sid"] or tx["action"] != "cancel_deletion" or p.issuer != tx["issuer"]:
        raise denied()
    async with rt.db.begin() as db:
        account = await db.scalar(
            select(Account)
            .join(ExternalIdentity)
            .where(
                ExternalIdentity.provider == p.name,
                ExternalIdentity.issuer == p.issuer,
                ExternalIdentity.subject == tx["sub"],
            )
            .with_for_update()
        )
        if not account:
            raise denied()
        await cancel_locked(db, account)
    response.delete_cookie(BIND, httponly=True, secure=True, samesite="strict")
