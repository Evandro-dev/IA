from fastapi import FastAPI
from starlette.responses import FileResponse
from starlette.staticfiles import StaticFiles

from app.core.config import ROOT

DIST = ROOT.parent / "frontend" / "dist"


def install(app: FastAPI):
    dist = DIST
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
