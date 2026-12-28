"""One-use browser grants after the provider callback. No subject reaches the SPA."""

import secrets
from typing import Literal

from fastapi import Request, Response

from app.domain.contracts import Fault, missing
from app.domain.identity import Strict
from app.infra import oidc
from app.infra.resources import Runtime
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


FIRST_ACCESS_SECONDS = 300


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


class FirstAccess(Strict):
    next: Literal["first_access"] = "first_access"
    provider: str
    csrf: str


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
    return tx.model_dump(), p


def clear_binding(response: Response):
    response.delete_cookie(BIND, httponly=True, secure=True, samesite="strict")


async def offer_first_access(rt: Runtime, response: Response, tx: Pending):
    browser, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    key = state_key("first", browser, csrf)
    await rt.redis.set(key, tx.model_dump_json(), ex=FIRST_ACCESS_SECONDS)
    response.set_cookie(
        BIND, browser, secure=True, httponly=True, samesite="strict", max_age=FIRST_ACCESS_SECONDS
    )
    return FirstAccess(provider=tx.name, csrf=csrf)


def first_access_key(request: Request):
    browser = request.cookies.get(BIND)
    csrf = request.headers.get("X-CSRF-Token")
    if not browser or not csrf:
        raise denied()
    return state_key("first", browser, csrf)


async def consume_first_access(rt: Runtime, key: str):
    tx, p = validate(rt, await rt.redis.getdel(key))
    if tx.action not in ("login", "register") or tx.sid:
        raise denied()
    return tx, p
