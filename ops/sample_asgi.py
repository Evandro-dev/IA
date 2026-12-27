"""Loaded on stdin by check_load in a short-lived, network-isolated container."""

import asyncio
import os
import resource
import statistics
import time
from uuid import uuid4

import httpx2
from app.auth import hasher
from app.config import settings
from app.infra.models import Account
from app.main import create_app


async def main():
    if (
        not settings.simulated
        or settings.openai_enabled
        or settings.work_mode != "test"
        or "/ia_bench_" not in os.environ["DATABASE_URL"]
    ):
        raise RuntimeError("Use check_load.py")
    app = create_app()
    async with app.router.lifespan_context(app):
        rt = app.state.runtime
        password = uuid4().hex
        names = [uuid4().hex for _ in range(3)]
        async with rt.db.begin() as db:
            for name in names:
                db.add(Account(username=name, password_hash=hasher.hash(password)))
        clients = [
            httpx2.AsyncClient(
                transport=httpx2.ASGITransport(app=app, client=(name, 80)),
                base_url="http://localhost/api/v1/",
                headers={"origin": "http://localhost:5173"},
            )
            for name in names
        ]
        times = {}

        async def call(client, action, path, **kwargs):
            start = time.perf_counter()
            reply = await client.request("POST" if kwargs else "GET", path, **kwargs)
            reply.raise_for_status()
            times.setdefault(action, []).append((time.perf_counter() - start) * 1000)
            return reply

        async def login(client, name):
            r = await call(
                client,
                "login",
                "auth/login",
                json={"username": name, "password": password},
            )
            client.headers["X-CSRF-Token"] = r.json()["csrf"]

        start = time.process_time()
        for _ in range(7):
            await asyncio.gather(
                *(
                    login(client, name)
                    for client, name in zip(clients, names, strict=True)
                )
            )
        for i in range(10):
            c = clients[i % 3]
            stream, history, upload = await asyncio.gather(
                call(
                    c,
                    "SSE",
                    "conversations/responses",
                    json={"text": "amostra", "request_id": str(uuid4())},
                ),
                call(c, "history", "conversations?limit=2&offset=0"),
                call(
                    c,
                    "upload",
                    "files",
                    files={"file": ("test.txt", b"a" * 32768, "text/plain")},
                ),
            )
            if (
                b"event: completed" not in stream.content
                or len(history.json()) > 2
                or upload.status_code != 201
            ):
                raise RuntimeError("Amostra incompleta")
        for client in clients:
            await client.aclose()
        print(
            "CPU seconds",
            round(time.process_time() - start, 2),
            "peak RSS KiB",
            resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        )
        for action, values in times.items():
            print(
                action,
                len(values),
                "p50",
                round(statistics.median(values), 1),
                "p95",
                round(statistics.quantiles(values, n=100, method="inclusive")[94], 1),
            )


asyncio.run(main())
