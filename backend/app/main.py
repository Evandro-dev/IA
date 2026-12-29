from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI

from app.api import frontend, health
from app.api.openapi import OrionAPI
from app.api.router import router
from app.core import exceptions, middlewares
from app.core.config import Settings, settings
from app.core.runtime import resources


def create_app(cfg: Settings = settings):
    @asynccontextmanager
    async def lifespan(application: FastAPI):
        async with resources(cfg) as rt:
            application.state.runtime = rt
            yield

    app = OrionAPI(
        title="IA",
        version="1.0.0",
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
        openapi_url=None if cfg.work_mode == "production" else "/openapi.json",
    )
    exceptions.install(app)
    middlewares.install(app, cfg)

    app.include_router(router)
    app.include_router(health.router)
    frontend.install(app, Path(__file__).resolve().parents[2] / "frontend" / "dist")
    return app


app = create_app()
