"""One-use browser grants after the provider callback. No subject reaches the SPA."""

from fastapi import Request, Response

from app.core.runtime import Runtime
from app.domain.exceptions import Fault, missing
from app.infra import oidc
from app.schemas.identity.base import Strict
from app.services.identity.sessions import digest

BIND = "__Host-ia_oidc"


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


def denied():
    return Fault(
        403,
        "identity",
        "Não foi possível confirmar a operação. Recomece pelo seu método de acesso.",
    )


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


async def finish(rt: Runtime, request: Request):
    key = state_key("finish", request.cookies.get(BIND, ""), "")
    tx, p = validate(rt, await rt.redis.getdel(key))
    return tx, p


def clear_binding(response: Response):
    response.delete_cookie(BIND, httponly=True, secure=True, samesite="strict")
