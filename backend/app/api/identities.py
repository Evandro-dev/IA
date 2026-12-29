import json
import secrets
from uuid import UUID

from authlib.common.errors import AuthlibBaseError
from fastapi import APIRouter, Request, Response
from httpx2 import HTTPError
from joserfc.errors import JoseError
from starlette.responses import RedirectResponse

from app.api.cookies import cookie, source
from app.api.social_proof import BIND, Pending, clear_binding, finish, provider, state_key
from app.core.auth import COOKIE
from app.core.dependencies import RT, User, get_current_user
from app.core.rate_limit import throttle
from app.core.runtime import Runtime
from app.domain.exceptions import Fault, missing
from app.infra import oidc
from app.schemas.identity.auth import Identity
from app.schemas.identity.identities import Completion, Start
from app.services.identity import federation, social
from app.services.identity.registration import VERSION
from app.services.identity.sessions import digest
from app.services.identity.social import denied

router = APIRouter(tags=["identity"])


PURPOSE = {
    "verify_username": "username",
    "verify_sessions": "sessions",
    "verify_deletion": "deletion",
    "reauthenticate": "identity",
}


async def signed_in(request: Request, rt: Runtime):
    token = request.cookies.get(COOKIE)
    if not token:
        return False
    return await social.signed_in(rt, token)


@router.get("/me/identities")
async def methods(rt: RT, user: User):
    return await social.methods(rt, user.id)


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
    proof = None
    if body.action == "link" or body.action in PURPOSE:
        u = await get_current_user(request, rt, request.cookies.get(COOKIE))
        sid, proof = await social.prove_session(rt, u, body.action, name)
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
                body.action in PURPOSE or body.action == "cancel_deletion",
            )
        )
    except AuthlibBaseError, HTTPError, JoseError, TypeError, KeyError, ValueError, OSError:
        # Provider exceptions may include client credentials or query parameters.
        raise Fault(503, "provider", "Provedor temporariamente indisponível.") from None
    tx = {
        "action": body.action,
        "session_proof": proof,
        "accepted_version": VERSION
        if (
            body.action in ("login", "register")
            and rt.cfg.signup_mode == "public"
            and body.accepted_version == VERSION
        )
        else None,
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


def browser_return(fragment: str):
    # A fragment alone shares the HTTP cache key of /login, including older cached shells.
    # This fixed, public URL contains no authorization parameters or session identifiers.
    return RedirectResponse("/login?oauth=return#" + fragment, 303)


async def callback(
    name: str, rt: RT, request: Request, state: str = "", code: str = "", iss: str | None = None
):
    p = provider(rt, name)
    browser = request.cookies.get(BIND, "")
    failure = browser_return("provider-error")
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
    except AuthlibBaseError, HTTPError, JoseError, TypeError, KeyError, ValueError, OSError:
        return failure
    pending = secrets.token_urlsafe(32)
    pending_tx = Pending(
        action=tx["action"],
        session_proof=tx.get("session_proof"),
        accepted_version=tx.get("accepted_version"),
        name=name,
        sid=tx["sid"],
        sub=profile.subject,
        issuer=p.issuer,
        client=p.client_id,
        full_name=profile.name,
        email=profile.email,
        email_verified=profile.email_verified,
    )
    await rt.redis.set(
        state_key("finish", pending, ""),
        pending_tx.model_dump_json(),
        ex=90,
    )
    destination = {
        "login": "provider-login",
        "register": "provider-login",
        "verify_username": "provider-username",
        "verify_sessions": "provider-sessions",
        "verify_deletion": "deletion-confirm",
        "cancel_deletion": "cancel-confirm",
    }.get(tx["action"], "provider-confirm")
    response = browser_return(destination)
    response.set_cookie(BIND, pending, secure=True, httponly=True, samesite="strict", max_age=90)
    return response


@router.post("/auth/oidc/complete")
async def complete(body: Completion, request: Request, response: Response, rt: RT) -> Identity:
    tx, p = await finish(rt, request)
    clear_binding(response)
    if tx.action in ("login", "register"):
        if body.mode != "access" or tx.sid or await signed_in(request, rt):
            raise denied()
        agent = request.headers.get("user-agent", "")
        result = await federation.login(rt, p, tx.sub, agent)
        if result is None:
            if rt.cfg.signup_mode != "public" or tx.accepted_version != VERSION:
                raise Fault(
                    403,
                    "signup",
                    "Cadastro indisponível ou termos atualizados. Volte e tente novamente.",
                )
            result = await federation.register(
                rt, p, tx.sub, tx.full_name, tx.email, tx.email_verified, agent
            )
        view, token = result
        cookie(rt, response, token, view)
        return view

    expected = tx.action if tx.action in ("verify_username", "verify_sessions") else "confirm"
    if not tx.sid or body.mode != expected:
        raise denied()
    user = await get_current_user(request, rt, request.cookies.get(COOKIE))
    if str(user.session) != tx.sid or digest(user.identity.csrf) != tx.session_proof:
        raise denied()
    if tx.action in PURPOSE:
        view, token = await federation.reauthenticate(
            rt, user.id, user.session, p, tx.sub, PURPOSE[tx.action], user.identity.csrf
        )
        cookie(rt, response, token, view)
        return view
    if tx.action != "link":
        raise denied()
    await federation.link(rt, user.id, user.session, p, tx.sub)
    return user.identity


@router.post("/auth/social/cancel-deletion", status_code=204)
async def cancel_social(request: Request, response: Response, rt: RT):
    tx, p = await finish(rt, request)
    if tx.sid or tx.action != "cancel_deletion" or await signed_in(request, rt):
        raise denied()
    await social.cancel_deletion(rt, p.name, p.issuer, tx.sub)
    clear_binding(response)
