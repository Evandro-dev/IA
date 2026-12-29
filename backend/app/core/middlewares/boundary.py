import json
import logging
import time
import uuid

from starlette.datastructures import Headers, MutableHeaders
from starlette.exceptions import HTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.config import Settings
from app.core.exceptions import problem
from app.core.middlewares.headers import apply_headers

log = logging.getLogger("uvicorn.error")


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
                apply_headers(h, rid, correlation, production=self.cfg.work_mode == "production")
                # HTML points to build-specific Vite files. Never reuse the previous entry page.
                if (
                    scope["path"].startswith("/api/")
                    or status >= 400
                    or h.get("content-type", "").startswith("text/html")
                ):
                    h["Cache-Control"] = "no-store"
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
