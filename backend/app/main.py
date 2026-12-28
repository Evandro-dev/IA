from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter, Depends, FastAPI, Request
from openai import OpenAIError
from sqlalchemy import func, select, text
from starlette.responses import FileResponse
from starlette.staticfiles import StaticFiles

from app.ai.gateway import upstream
from app.api import (
    account,
    ai,
    boundary,
    containers,
    deletion,
    devices,
    email,
    files,
    identities,
    library,
    memory,
    policy,
    preferences,
    projects,
    recovery,
    registration,
    tasks,
)
from app.api.auth import router as auth
from app.auth import require_admin
from app.config import Settings, settings
from app.infra.models import Run, Task
from app.infra.resources import RT, resources
from app.services.mail_events import metrics as mail_metrics


def create_app(cfg: Settings = settings):
    @asynccontextmanager
    async def lifespan(application: FastAPI):
        async with resources(cfg) as rt:
            application.state.runtime = rt
            yield

    app = FastAPI(
        title="IA",
        version="1.0.0",
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
        openapi_url=None if cfg.work_mode == "production" else "/openapi.json",
    )
    boundary.install(app, cfg)

    @app.exception_handler(OpenAIError)
    async def provider_error(_: Request, e: OpenAIError):
        fault = upstream(e)
        return boundary.problem(fault.status, fault.code, fault.message)

    api = APIRouter(prefix="/api/v1")
    for router in (
        auth,
        registration.router,
        recovery.router,
        identities.router,
        account.router,
        devices.router,
        deletion.router,
        email.router,
        preferences.router,
        projects.router,
        memory.router,
        library.router,
        files.router,
        containers.router,
        ai.router,
        tasks.router,
    ):
        api.include_router(router)
    admin = APIRouter(dependencies=[Depends(require_admin)])
    admin.include_router(policy.router)

    @admin.get("/admin/metrics", tags=["monitoring"])
    async def metrics(rt: RT):
        async with rt.db() as db:
            states = await db.execute(select(Task.state, func.count()).group_by(Task.state))
            usage = await db.execute(
                select(
                    func.sum(Run.input_tokens),
                    func.sum(Run.output_tokens),
                    func.sum(Run.estimated_microusd),
                )
            )
            tokens, out, cost = usage.one()
            queue = await db.execute(
                select(
                    Task.kind,
                    Task.state,
                    func.count().label("count"),
                    func.min(Task.created_at).label("oldest"),
                    func.sum(Task.attempts).label("attempts"),
                )
                .where(Task.kind.in_(("capture", "cleanup")), Task.state != "done")
                .group_by(Task.kind, Task.state)
            )
        return {
            "mail": await mail_metrics(rt),
            "maintenance": [dict(r) for r in queue.mappings()],
            "tasks": {status: count for status, count in states.all()},
            "orphan_objects": await rt.redis.get("ia:v1:storage:orphans"),
            "worker": bool(await rt.redis.get("ia:v1:worker")),
            "input": tokens,
            "output": out,
            "estimated_microusd": cost,
        }

    api.include_router(admin)
    app.include_router(api)

    @app.get("/health/live", tags=["monitoring"])
    @app.head("/health/live", include_in_schema=False)
    async def live():
        return {"status": "ok"}

    @app.get("/health/ready", tags=["monitoring"])
    async def ready(rt: RT):
        async with rt.db() as db:
            await db.execute(text("SELECT 1 FROM accounts LIMIT 1"))
        await rt.redis.ping()
        return {"status": "ready"}

    dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    if (dist / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

        @app.get("/login", include_in_schema=False)
        @app.get("/register", include_in_schema=False)
        @app.get("/forgot-password", include_in_schema=False)
        @app.get("/reset-password", include_in_schema=False)
        @app.get("/projects/{id}", include_in_schema=False)
        @app.get("/settings", include_in_schema=False)
        @app.get("/settings/{section}", include_in_schema=False)
        @app.get("/library", include_in_schema=False)
        @app.get("/tasks", include_in_schema=False)
        @app.get("/verify", include_in_schema=False)
        @app.get("/c/{conversation_id}", include_in_schema=False)
        @app.get("/", include_in_schema=False)
        async def home():
            return FileResponse(dist / "index.html")

    return app


app = create_app()
