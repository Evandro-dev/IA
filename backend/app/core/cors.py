from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

from app.core.config import Settings


def install(app: FastAPI, cfg: Settings):
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"],
        allow_headers=["Content-Type", "X-CSRF-Token", "X-Client-Request-Id", "X-IA-Activity"],
        expose_headers=["X-Request-Id", "X-Correlation-Id"],
    )
