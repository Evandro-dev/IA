# backend/app/routes/web/frontend.py
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles


def mount_frontend(
    app: FastAPI,
    *,
    project_root: Path | None = None,
    base_url: str = "",
    spa_fallback: bool = True,
) -> None:
    """
    Serve the static frontend from <repo>/frontend on the same origin as the API.
    Assets return real 404s; only app navigation falls back to index.html.
    """

    if project_root is None:
        # backend/app/routes/web/frontend.py -> repo root
        project_root = Path(__file__).resolve().parents[4]

    frontend_dir = project_root / "frontend"
    html_dir = frontend_dir / "html"
    index_html = html_dir / "index.html"

    if not frontend_dir.exists():
        print(f"Frontend directory not found: {frontend_dir}")
        return

    base = base_url.rstrip("/")

    mounts = {
        "css": frontend_dir / "css",
        "js": frontend_dir / "js",
        "img": frontend_dir / "img",
    }

    for name, directory in mounts.items():
        if directory.exists():
            app.mount(
                f"{base}/{name}",
                StaticFiles(directory=directory, html=False),
                name=name,
            )

    @app.get(base or "/", include_in_schema=False)
    def index():
        if index_html.exists():
            return FileResponse(index_html)
        return JSONResponse(
            status_code=404,
            content={"detail": "Frontend nao encontrado (frontend/html/index.html)."},
        )

    @app.get(f"{base}/favicon.ico", include_in_schema=False)
    def favicon():
        ico_root = frontend_dir / "favicon.ico"
        if ico_root.exists():
            return FileResponse(ico_root)
        ico_img = frontend_dir / "img" / "favicon.ico"
        if ico_img.exists():
            return FileResponse(ico_img)
        return JSONResponse(status_code=404, content={"detail": "Not Found"})

    for item in frontend_dir.iterdir():
        if item.is_file() and item.name not in ("index.html", "favicon.ico"):
            route_path = f"{base}/{item.name}" if base else f"/{item.name}"

            def make_file_response(path: Path):
                def handler():
                    return FileResponse(path)

                return handler

            app.get(route_path, include_in_schema=False)(make_file_response(item))

    if spa_fallback:
        @app.get(f"{base}/{{full_path:path}}", include_in_schema=False)
        def spa_fallback_handler(full_path: str):
            if full_path.startswith((
                "api/",
                "js/",
                "css/",
                "img/",
                "favicon.ico",
            )):
                return JSONResponse(status_code=404, content={"detail": "Not Found"})

            if index_html.exists():
                return FileResponse(index_html)

            return JSONResponse(status_code=404, content={"detail": "Not Found"})
