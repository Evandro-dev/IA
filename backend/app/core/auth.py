from datetime import UTC, datetime

from fastapi import Request, Response
from fastapi.security import APIKeyCookie

from app.core.runtime import Runtime
from app.schemas.identity.auth import Identity
from app.services.identity.sessions import digest

COOKIE = "ia_session"

session_cookie = APIKeyCookie(name=COOKIE, auto_error=False)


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


GRANT = "ia_grant"

BROWSER = "ia_enrollment"


def proof(request: Request):
    return request.cookies.get(GRANT, ""), request.headers.get("x-csrf-token", "")


def bind_browser(rt: Runtime, response: Response, secret: str):
    response.set_cookie(
        BROWSER,
        secret,
        path="/api/v1/auth",
        max_age=rt.cfg.verification_minutes * 60,
        httponly=True,
        samesite="strict",
        secure=rt.cfg.public_origin.startswith("https://"),
    )


BIND = "__Host-ia_oidc"


def clear_binding(response: Response):
    response.delete_cookie(BIND, httponly=True, secure=True, samesite="strict")
