import json
import logging
import secrets

from authlib.common.errors import AuthlibBaseError
from httpx2 import HTTPError
from joserfc.errors import ClaimError, JoseError

from app.core.runtime import Runtime
from app.core.security import digest
from app.domain.exceptions import Fault, missing
from app.infra import oidc
from app.schemas.identity.base import Strict
from app.schemas.identity.identities import Start
from app.services.identity import federation
from app.services.identity.registration import VERSION
from app.services.identity.social import denied

log = logging.getLogger("uvicorn.error")


def rejection_reason(exc: Exception) -> str:
    # Never log raw provider responses, exception messages, codes or token contents.
    if isinstance(exc, ClaimError) and exc.claim in {
        "iat",
        "exp",
        "nbf",
        "aud",
        "nonce",
        "azp",
        "iss",
        "at_hash",
    }:
        return "claim_" + exc.claim
    if isinstance(exc, AuthlibBaseError) and exc.error in {
        "invalid_client",
        "invalid_grant",
        "invalid_request",
        "temporarily_unavailable",
    }:
        return exc.error
    if isinstance(exc, HTTPError | OSError):
        return "provider_http"
    if isinstance(exc, JoseError):
        return "id_token"
    return "provider_response"


PURPOSE = {
    "verify_username": "username",
    "verify_sessions": "sessions",
    "verify_deletion": "deletion",
    "reauthenticate": "identity",
}


def provider(rt: Runtime, name: str):
    if name == "github":
        if not rt.github or (rt.cfg.work_mode == "test") != (rt.github.transport is not None):
            raise missing()
        return rt.github.provider
    p = oidc.configured(rt.cfg).get(name)
    if not p:
        raise missing()
    return p


def state_key(name: str, browser: str, state: str):
    return "ia:v1:oidc:" + digest(name + "." + browser + "." + state)


class Pending(Strict):
    name: str
    issuer: str
    client: str
    sub: str
    sid: str
    action: str
    full_name: str | None = None
    email: str | None = None
    email_verified: bool = False

    accepted_version: str | None = None
    session_proof: str | None = None


def validate(rt: Runtime, value: str | bytes | None):
    if not value:
        raise denied()
    tx = Pending.model_validate_json(value)
    p = provider(rt, tx.name)
    if tx.client != p.client_id or tx.issuer != p.issuer:
        raise denied()
    return tx, p


async def finish(rt: Runtime, binding: str):
    key = state_key("finish", binding, "")
    tx, p = validate(rt, await rt.redis.getdel(key))
    return tx, p


async def authorize(rt: Runtime, p: oidc.Provider, body: Start, sid: str, proof: str | None):
    name = p.name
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
    return url, browser


async def resolve_callback(
    rt: Runtime, name: str, browser: str, state: str, code: str, iss: str | None
):
    p = provider(rt, name)
    if not browser or not state:
        log.warning("oauth callback rejected provider=%s reason=missing_binding", name)
        return None
    value = await rt.redis.getdel(state_key(name, browser, state))
    if not value:
        log.warning("oauth callback rejected provider=%s reason=invalid_state", name)
        return None
    if not code:
        log.warning("oauth callback rejected provider=%s reason=no_code", name)
        return None
    tx = json.loads(value)
    if (iss and iss != p.issuer) or tx["issuer"] != p.issuer or tx["client"] != p.client_id:
        log.warning("oauth callback rejected provider=%s reason=provider_mismatch", name)
        return None
    try:
        profile = (
            await rt.github.resolve(code, tx["verifier"])
            if name == "github" and rt.github
            else await oidc.resolve(p, code, tx["verifier"], tx["nonce"])
        )
    except (
        AuthlibBaseError,
        HTTPError,
        JoseError,
        TypeError,
        KeyError,
        ValueError,
        OSError,
    ) as exc:
        log.warning("oauth callback rejected provider=%s reason=%s", name, rejection_reason(exc))
        return None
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
    return tx["action"], pending


async def sign_in(rt: Runtime, p: oidc.Provider, tx: Pending, agent: str):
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
    return result
