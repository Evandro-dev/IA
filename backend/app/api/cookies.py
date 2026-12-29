from datetime import UTC, datetime

from fastapi import Request, Response

from app.core.auth import COOKIE
from app.core.runtime import Runtime
from app.schemas.identity.auth import Identity
from app.services.identity.sessions import digest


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
