from fastapi import FastAPI
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.core import cors
from app.core.config import Settings
from app.core.middlewares.boundary import Boundary


def install(app: FastAPI, cfg: Settings):
    # Starlette wraps the last registered middleware around the others.
    cors.install(app, cfg)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=cfg.hosts)
    app.add_middleware(Boundary, cfg=cfg)
