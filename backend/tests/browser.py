"""Local browser test against the production bundle, test DB and real queue."""

import asyncio
import os
import secrets
import subprocess
from pathlib import Path

import uvicorn

from app.core.config import settings
from app.core.runtime import resources
from app.db.models import Account
from app.entrypoints.main import create_app
from app.services.identity.credentials import hasher
from app.services.jobs import claim, process


async def run():
    if (
        settings.work_mode != "test"
        or not settings.database_url
        or not settings.database_url.get_secret_value().endswith("/ia_test")
        or settings.openai_enabled
    ):
        raise RuntimeError("Requires WORK_MODE=test, ia_test and AI disabled")
    frontend = await asyncio.to_thread(lambda: Path(__file__).resolve().parents[2] / "frontend")
    if not await asyncio.to_thread((frontend / "dist/index.html").is_file):
        raise RuntimeError("Run npm run build")
    password = secrets.token_urlsafe(25)
    username = "demo" + secrets.token_hex(5)
    cfg = settings.model_copy(
        update={
            "origins": ["http://127.0.0.1:48080"],
            "ai_provider": "mock",
            "objects_dir": frontend.parent / ".tools" / "validation" / "browser-objects",
        }
    )
    server = uvicorn.Server(
        uvicorn.Config(create_app(cfg), host="127.0.0.1", port=48080, access_log=False)
    )
    serve = asyncio.create_task(server.serve())
    try:
        while not server.started:
            if serve.done():
                raise RuntimeError("Server failed")
            await asyncio.sleep(0.1)
        async with resources(cfg) as rt:
            async with rt.db.begin() as db:
                db.add(Account(username=username, password_hash=hasher.hash(password), admin=False))
            env = {
                key: os.environ[key]
                for key in (
                    "PATH",
                    "USERPROFILE",
                    "LOCALAPPDATA",
                    "HOME",
                    "SystemRoot",
                    "TEMP",
                    "TMP",
                    "PLAYWRIGHT_BROWSERS_PATH",
                )
                if key in os.environ
            }
            env.update(LOCAL_TEST_USER=username, LOCAL_TEST_PASS=password)
            proc = asyncio.create_task(
                asyncio.to_thread(
                    subprocess.run,
                    ["node", "e2e/fullstack.ts"],
                    cwd=frontend,
                    env=env,
                    timeout=100,
                    check=True,
                )
            )
            while not proc.done():
                job = await claim(rt)
                if job:
                    await process(rt, job)
                await asyncio.sleep(0.3)
            await proc
    finally:
        server.should_exit = True
        await serve


if __name__ == "__main__":
    asyncio.run(run(), loop_factory=asyncio.SelectorEventLoop)
