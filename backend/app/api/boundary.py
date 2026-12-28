import json
import logging
import time
import uuid

from anyio import CancelScope
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from redis.exceptions import RedisError
from sqlalchemy.exc import SQLAlchemyError
from starlette.datastructures import Headers, MutableHeaders
from starlette.exceptions import HTTPException
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import JSONResponse, Response, StreamingResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.config import Settings
from app.domain.contracts import Fault

log = logging.getLogger("uvicorn.error")


def problem(status: int, code: str, message: str):
    return JSONResponse({"code": code, "message": message}, status_code=status)


class Boundary:
    def __init__(self, app: ASGIApp, cfg: Settings):
        self.app = app
        self.cfg = cfg

    async def __call__(self, scope: Scope, receive: Receive, send: Send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = Headers(scope=scope)
        start = time.monotonic()
        rid = uuid.uuid4().hex
        try:
            correlation = uuid.UUID(headers.get("x-client-request-id", "")).hex
        except ValueError:
            correlation = rid
        status = 500
        started = False
        size = 0
        limit = (
            (self.cfg.max_upload_mb + 1) * 1024**2
            if scope["path"] == "/api/v1/files"
            else 256 * 1024
        )

        async def bounded():
            nonlocal size
            event = await receive()
            size += len(event.get("body", b""))
            if size > limit:
                raise HTTPException(413)
            return event

        async def respond(event: Message):
            nonlocal status, started
            if event["type"] == "http.response.start":
                status = event["status"]
                started = True
                h = MutableHeaders(scope=event)
                h.update(
                    {
                        "X-Request-ID": rid,
                        "X-Correlation-ID": correlation,
                        "X-Content-Type-Options": "nosniff",
                        "Referrer-Policy": "no-referrer",
                        "Permissions-Policy": "camera=(), microphone=(self), geolocation=(), payment=()",
                        "X-Frame-Options": "DENY",
                        "Content-Security-Policy": "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' blob: data:; media-src 'self' blob:; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
                    }
                )
                # HTML points to build-specific Vite files. Never reuse the previous entry page.
                if (
                    scope["path"].startswith("/api/")
                    or status >= 400
                    or h.get("content-type", "").startswith("text/html")
                ):
                    h["Cache-Control"] = "no-store"
                if self.cfg.work_mode == "production":
                    h["Strict-Transport-Security"] = "max-age=31536000"
            await send(event)

        try:
            if (
                scope["method"] not in {"GET", "HEAD", "OPTIONS"}
                and headers.get("origin") not in self.cfg.origins
            ):
                return await problem(403, "origin", "Origem inválida.")(scope, receive, respond)
            if int(headers.get("content-length", "0")) > limit:
                return await problem(413, "too_large", "Requisição muito grande.")(
                    scope, receive, respond
                )
            await self.app(scope, bounded, respond)
        except (RuntimeError, TypeError, KeyError, ValueError, OSError) as exc:
            log.error(json.dumps({"id": rid, "error": type(exc).__name__}))
            if not started:
                await problem(500, "internal", "Erro interno.")(scope, receive, respond)
        finally:
            log.info(
                json.dumps(
                    {
                        "id": rid,
                        "correlation": correlation,
                        "route": getattr(scope.get("route"), "path", "-"),
                        "status": status,
                        "ms": round((time.monotonic() - start) * 1000),
                    }
                )
            )


def install(app: FastAPI, cfg: Settings):
    @app.exception_handler(Fault)
    async def domain(_: Request, e: Fault):
        response = problem(e.status, e.code, e.message)
        if e.status == 429:
            response.headers["Retry-After"] = "60"
        return response

    @app.exception_handler(HTTPException)
    async def http(request: Request, e: HTTPException):
        if e.status_code == 404 and request.url.path.startswith("/assets/"):
            return Response(status_code=404)
        return problem(e.status_code, "http_error", "Requisição recusada.")

    @app.exception_handler(RequestValidationError)
    async def validation(_: Request, e: RequestValidationError):
        return problem(422, "invalid", "Confira os dados enviados.")

    @app.exception_handler(SQLAlchemyError)
    @app.exception_handler(RedisError)
    async def storage(_: Request, e: Exception):
        return problem(503, "storage", "Persistência temporariamente indisponível.")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"],
        allow_headers=["Content-Type", "X-CSRF-Token", "X-Client-Request-Id", "X-IA-Activity"],
        expose_headers=["X-Request-Id", "X-Correlation-Id"],
    )
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=cfg.hosts)
    app.add_middleware(Boundary, cfg=cfg)


class ManagedStream(StreamingResponse):
    async def stream_response(self, send: Send) -> None:
        try:
            await super().stream_response(send)
        finally:
            with CancelScope(shield=True):
                close = getattr(self.body_iterator, "aclose", None)
                if close:
                    await close()
