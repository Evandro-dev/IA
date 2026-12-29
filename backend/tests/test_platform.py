import asyncio
import json
import os
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import httpx2 as http
from fastapi.testclient import TestClient
from openai import AsyncOpenAI
from redis.exceptions import RedisError
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.ai.catalog import ASTRA
from app.core.config import Settings
from app.core.principal import Principal
from app.core.rate_limit import throttle
from app.db.models import Account, Resource, Run, Session
from app.domain.exceptions import Fault
from app.domain.files import validate_header
from app.entrypoints.main import create_app
from app.schemas.ai.responses import Turn
from app.schemas.identity.auth import Identity
from app.services.ai.stream import start_stream
from app.services.identity.credentials import hasher
from app.services.jobs import claim, process

ORIGIN = "http://localhost:5173"
API = "/api/v1"


class BoundaryTests(unittest.TestCase):
    def setUp(self):
        self.client = self.enterContext(
            TestClient(create_app(Settings(work_mode="test")), base_url="http://localhost")
        )

    def test_contract(self):
        spec = self.client.get("/openapi.json").json()
        self.assertIn("post", spec["paths"][API + "/conversations/{id}/responses"])
        self.assertFalse(any("stream?" in key for key in spec["paths"]))
        self.assertEqual(self.client.get(API + "/conversations").status_code, 401)
        self.assertEqual(self.client.get(API + "/admin/policies/eval").status_code, 401)

    def test_static_entry_and_oauth_return_never_reuse_old_build(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        dist = root / "frontend" / "dist"
        (dist / "assets").mkdir(parents=True)
        shell = '<link rel="stylesheet" href="/assets/index-new.css">'
        (dist / "index.html").write_text(shell, encoding="utf8")
        (dist / "assets" / "index-new.css").write_text("body{}", encoding="utf8")
        with patch("app.api.frontend.DIST", dist):
            app = create_app(Settings(work_mode="test"))
        client = self.enterContext(TestClient(app, base_url="http://localhost"))
        for path in ("/", "/login", "/login?oauth=return", "/register", "/settings/account"):
            response = client.get(path)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.text, shell)
            self.assertEqual(response.headers["cache-control"], "no-store")
        live = client.get("/assets/index-new.css")
        self.assertEqual(live.status_code, 200)
        self.assertTrue(live.headers["content-type"].startswith("text/css"))
        self.assertEqual(live.headers["x-content-type-options"], "nosniff")
        old = client.get("/assets/index-old.css")
        self.assertEqual(old.status_code, 404)
        self.assertEqual(old.content, b"")
        self.assertEqual(old.headers["cache-control"], "no-store")
        self.assertEqual(client.get(API + "/unknown").json()["code"], "http_error")

    def test_headers_and_preflight(self):
        result = self.client.head("/health/live", headers={"X-Client-Request-Id": "invalid"})
        self.assertEqual(result.status_code, 200)
        self.assertIn("frame-ancestors 'none'", result.headers["content-security-policy"])
        self.assertEqual(len(result.headers["x-request-id"]), 32)
        self.assertEqual(self.client.get("/", headers={"Host": "foreign.invalid"}).status_code, 400)
        res = self.client.options(
            API + "/auth/login", headers={"Origin": ORIGIN, "Access-Control-Request-Method": "POST"}
        )
        self.assertEqual(res.headers["access-control-allow-origin"], ORIGIN)

    def test_origin_and_size(self):
        self.assertEqual(
            self.client.post(
                API + "/auth/login", headers={"origin": "https://foreign.invalid"}
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                API + "/auth/login", headers={"origin": ORIGIN}, content=b"x" * 270000
            ).status_code,
            413,
        )

    def test_untrusted_types(self):
        for name in ("../secret.txt", ".env", "x.exe", "x.png", "x\\file.txt"):
            with self.assertRaises(Fault):
                validate_header(name, "text/plain", b"abc")
        self.assertEqual(
            validate_header("a.pdf", "application/pdf", b"%PDF-1.7"), "application/pdf"
        )
        with self.assertRaises(ValueError):
            Turn.model_validate({"text": "x", "request_id": uuid4(), "mcp_tools": [{}]})

    def test_cost(self):
        self.assertEqual(ASTRA.estimate(100, 10, 5, 1), 774)


@unittest.skipUnless(
    os.getenv("IA_INTEGRATION") == "1", "Requires a dedicated PostgreSQL and Redis"
)
class PlatformFixture(unittest.IsolatedAsyncioTestCase):
    loop_factory = asyncio.SelectorEventLoop

    async def asyncSetUp(self):
        cfg = Settings()
        if (
            not cfg.database_url
            or not cfg.database_url.get_secret_value().endswith("/ia_test")
            or cfg.work_mode != "test"
            or cfg.openai_enabled
        ):
            self.fail("Use database ia_test and WORK_MODE=test with AI disabled")
        self.app = create_app(cfg)
        life = self.app.router.lifespan_context(self.app)
        await life.__aenter__()
        self.addAsyncCleanup(life.__aexit__, None, None, None)
        self.rt = self.app.state.runtime
        self.name = uuid4().hex

        # Use real Redis windows but never charge the pilot or a different test.
        async def isolated_limit(rt, key, limit, seconds=60):
            await throttle(rt, f"fixture:{self.name}:{key}", limit, seconds)

        for module in ("services.identity.limits", "api.identity.identities"):
            self.enterContext(patch(f"app.{module}.throttle", new=isolated_limit))
        self.password = uuid4().hex
        self.account = Account(
            username=self.name, password_hash=hasher.hash(self.password), admin=False
        )
        async with self.rt.db.begin() as db:
            db.add(self.account)
        self.client = http.AsyncClient(
            transport=http.ASGITransport(app=self.app, client=(self.name, 80)),
            base_url="http://localhost/api/v1/",
            headers={"origin": ORIGIN},
        )
        self.addAsyncCleanup(self.client.aclose)
        self.calls = []
        self.turns = []
        self.expire = False

        async def mock(req: http.Request):
            path = req.url.path
            self.calls.append((req.method, path))
            if req.method == "DELETE":
                if getattr(self, "deleted_remotely", False):
                    return http.Response(
                        404, json={"error": {"code": "not_found", "message": "absent"}}
                    )
                return http.Response(200, json={"id": "file_1", "deleted": True, "object": "file"})
            if path.endswith("/uploads"):
                return http.Response(200, json={"id": "upload_1", "status": "pending"})
            if path.endswith("/parts"):
                if self.quota:
                    return http.Response(400, json={"error": {"message": "bad part"}})
                return http.Response(200, json={"id": "part_" + str(len(self.calls))})
            if path.endswith("/complete"):
                self.assertEqual(len(json.loads(req.content)["part_ids"]), 2)
                return http.Response(
                    200, json={"id": "upload_1", "status": "completed", "file": {"id": "file_big"}}
                )
            if path.endswith("/cancel"):
                return http.Response(200, json={"id": "upload_1", "status": "cancelled"})
            if path.endswith("/containers"):
                body = json.loads(req.content)
                self.assertEqual(body["network_policy"], {"type": "disabled"})
                return http.Response(
                    200,
                    json={
                        "id": "cntr_1",
                        "name": "demo",
                        "status": "running",
                        "object": "container",
                        "created_at": 0,
                    },
                )
            if path.endswith("/containers/cntr_1/files"):
                return http.Response(
                    200,
                    json={
                        "object": "list",
                        "has_more": False,
                        "data": [
                            {
                                "id": "cfile_1",
                                "container_id": "cntr_1",
                                "path": "/mnt/data/download.csv",
                                "source": "assistant",
                                "bytes": 6,
                                "created_at": 0,
                                "object": "container.file",
                            }
                        ],
                    },
                )
            if path.endswith("/content"):
                return http.Response(200, content=b"sample")
            if path.endswith("/files"):
                return http.Response(
                    200,
                    json={
                        "id": "file_1",
                        "filename": "test.txt",
                        "purpose": "user_data",
                        "created_at": 0,
                        "bytes": 6,
                        "object": "file",
                        "status": "processed",
                    },
                )
            data = json.loads(req.content)
            self.turns.append(data)
            if self.expire:
                self.expire = False
                return http.Response(
                    404,
                    json={"error": {"code": "previous_response_not_found", "message": "expired"}},
                )
            self.assertEqual(data["model"], ASTRA.id)
            if self.quota:
                return http.Response(
                    429,
                    json={
                        "error": {"code": "insufficient_quota", "message": "never expose details"}
                    },
                )
            response = {
                "id": "resp_" + uuid4().hex,
                "model": ASTRA.id,
                "output": [],
                "status": "completed",
                "usage": {
                    "input_tokens": 50,
                    "output_tokens": 2,
                    "input_tokens_details": {"cached_tokens": 0, "cache_write_tokens": 0},
                },
            }
            events = [
                {"type": "response.output_text.delta", "delta": "Oi!"},
                {"type": "response.completed", "response": response},
            ]
            return http.Response(
                200,
                headers={"Content-Type": "text/event-stream"},
                content="".join("data: " + json.dumps(e) + "\n\n" for e in events),
            )

        self.quota = False
        self.mock = AsyncOpenAI(
            api_key="fixture",
            base_url="https://provider.invalid/v1",
            http_client=http.AsyncClient(transport=http.MockTransport(mock)),
            max_retries=0,
        )
        self.addAsyncCleanup(self.mock.close)

    async def login(self):
        res = await self.client.post(
            "auth/login", json={"username": self.name, "password": self.password}
        )
        self.assertEqual(res.status_code, 200, res.text)
        self.assertIn("HttpOnly", res.headers["set-cookie"])
        self.client.headers["X-CSRF-Token"] = res.json()["csrf"]


class Integration(PlatformFixture):
    async def test_readiness_does_not_query_postgres_when_redis_is_down(self):
        with (
            patch.object(self.rt.redis, "ping", new_callable=AsyncMock, side_effect=RedisError),
            patch("app.services.monitoring.probe") as probe,
        ):
            result = await self.client.get("http://localhost/health/ready")
        self.assertEqual(result.status_code, 503)
        self.assertEqual(result.json()["code"], "storage")
        probe.assert_not_awaited()

    async def test_readiness_requires_postgres_after_redis_succeeds(self):
        with patch("app.services.monitoring.probe", side_effect=SQLAlchemyError):
            result = await self.client.get("http://localhost/health/ready")
        self.assertEqual(result.status_code, 503)
        self.assertEqual(result.json()["code"], "storage")

    async def test_isolation_session_and_redis(self):
        await self.login()
        self.assertEqual((await self.client.get("http://localhost/health/ready")).status_code, 200)
        self.assertEqual((await self.client.get("admin/metrics")).status_code, 403)
        bad = await self.client.post(
            "projects", headers={"X-CSRF-Token": "bad"}, json={"title": "p"}
        )
        self.assertEqual(bad.status_code, 403)
        async with self.rt.db.begin() as db:
            other = Account(username=uuid4().hex, password_hash=self.account.password_hash)
            db.add(other)
            await db.flush()
            file = Resource(
                owner=other.id,
                kind="file",
                remote=uuid4().hex,
                name="private",
                size=1,
                mime="text/plain",
            )
            db.add(file)
        self.assertEqual((await self.client.get(f"files/{file.id}")).status_code, 404)
        self.assertEqual((await self.client.delete(f"files/{file.id}")).status_code, 404)
        await throttle(self.rt, self.name, 1)
        with self.assertRaises(Fault):
            await throttle(self.rt, self.name, 1)
        self.assertGreater(await self.rt.redis.ttl("ia:v1:limit:" + self.name), 0)
        self.assertEqual((await self.client.delete("auth/session")).status_code, 204)
        self.assertEqual((await self.client.get("auth/session")).status_code, 401)

    async def test_resuming_unapproved_task_still_requires_approval(self):
        await self.login()
        task = (await self.client.post("tasks", json={"kind": "policy_eval"})).json()
        path = "tasks/" + task["id"]
        await self.client.patch(path, json={"action": "cancel"})
        res = await self.client.patch(path, json={"action": "resume"})
        self.assertEqual(res.json()["state"], "pending")
        self.assertIsNone(await claim(self.rt))

    async def test_approval_cancel_resume_worker(self):
        await self.login()
        task = (
            await self.client.post("tasks", json={"kind": "tool_plan", "goal": "Analisar CSV"})
        ).json()
        path = "tasks/" + task["id"]
        for action in ["approve", "cancel", "resume"]:
            res = await self.client.patch(path, json={"action": action})
            self.assertEqual(res.status_code, 200, res.text)
        job = await claim(self.rt)
        if not job:
            self.fail("queue empty")
        await process(self.rt, job)
        row = (await self.client.get("tasks")).json()[0]
        self.assertEqual(row["state"], "done", row)
        self.assertIn("code", row["result"])
        self.assertGreaterEqual(len((await self.client.get(path + "/events")).json()), 6)

    async def test_files_stream_usage_delete(self):
        await self.login()
        chat = (await self.client.post("conversations", json={"title": "Chat"})).json()
        path = "conversations/" + chat["id"]
        turn = {"text": "Olá", "request_id": str(uuid4())}
        self.assertEqual((await self.client.post(path + "/responses", json=turn)).status_code, 503)
        self.app.state.runtime = replace(self.rt, provider=self.mock)
        res = await self.client.post("files", files={"file": ("test.txt", b"sample", "text/plain")})
        self.assertEqual(res.status_code, 201, res.text)
        key = res.json()["id"]
        content = await self.client.get(f"files/{key}/content")
        self.assertEqual(content.content, b"sample")
        turn["attachments"] = [key]
        result = await self.client.post(path + "/responses", json=turn)
        self.assertIn("event: completed", result.text, result.text)
        self.assertIn("Oi!", result.text)
        self.assertEqual((await self.client.post(path + "/responses", json=turn)).status_code, 409)
        self.assertEqual(len((await self.client.get(path + "/messages")).json()), 2)
        self.assertEqual((await self.client.get("runs")).json()[0]["input_tokens"], 50)
        self.quota = True
        turn["request_id"] = str(uuid4())
        failed = await self.client.post(path + "/responses", json=turn)
        self.assertIn("quota", failed.text)
        self.assertNotIn("never expose", failed.text)
        self.assertEqual((await self.client.delete(path)).status_code, 204)
        self.assertEqual((await self.client.get(path + "/messages")).status_code, 404)
        while job := await claim(self.rt):
            await process(self.app.state.runtime, job)
        self.assertIn(("DELETE", "/v1/files/file_1"), self.calls)
        async with self.rt.db() as db:
            self.assertIsNone(
                await db.scalar(select(Resource).where(Resource.owner == self.account.id))
            )

    async def test_cancelled_stream_releases_conversation(self):
        await self.login()
        from uuid import UUID

        key = UUID((await self.client.post("conversations", json={"title": "cancel"})).json()["id"])
        async with self.rt.db() as db:
            sid = await db.scalar(select(Session.id).where(Session.owner == self.account.id))
        if not sid:
            self.fail("No session")
        principal = Principal(
            self.account.id, sid, Identity(username=self.name, admin=False, csrf="test")
        )
        body = Turn(text="example", request_id=uuid4())
        rt = replace(self.rt, provider=self.mock)
        gen = await start_stream(rt, principal, key, body)
        self.assertIn(b"ready", await anext(gen))
        with self.assertRaises(Fault):
            await start_stream(rt, principal, key, Turn(text="second", request_id=uuid4()))
        await gen.aclose()
        async with rt.db() as db:
            self.assertEqual(
                await db.scalar(select(Run.status).where(Run.conversation_id == key)), "cancelled"
            )
        self.assertEqual(self.calls, [])

    async def test_container_registry(self):
        await self.login()
        self.assertEqual(
            (await self.client.post("containers", json={"title": "demo"})).status_code, 403
        )
        rt = replace(
            self.rt,
            provider=self.mock,
            cfg=self.rt.cfg.model_copy(update={"openai_code_interpreter": True}),
        )
        self.app.state.runtime = rt
        key = (await self.client.post("containers", json={"title": "demo"})).json()["id"]
        assets = (await self.client.post("containers/" + key + "/sync")).json()
        self.assertEqual(assets[0]["name"], "download.csv")
        self.assertEqual(
            (await self.client.get("files/" + assets[0]["id"] + "/content")).content, b"sample"
        )
        self.assertEqual((await self.client.delete("containers/" + key)).status_code, 202)
        while job := await claim(rt):
            await process(rt, job)
        self.assertIn(("DELETE", "/v1/containers/cntr_1"), self.calls)
        self.assertEqual((await self.client.get("containers")).json(), [])

    async def test_decline_secret_and_invalid_files(self):
        await self.login()
        for sample in [b"test" + b" " * 9000 + b"\x00", b"OPENAI_API_KEY=" + b"sample", b"\xff"]:
            res = await self.client.post(
                "files", files={"file": ("test.txt", sample, "text/plain")}
            )
            self.assertIn(res.status_code, (422, 415))
        self.assertEqual(self.calls, [])

    async def test_memory_and_preferences(self):
        await self.login()
        result = await self.client.put("settings", json={"mode": "thinking"})
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual((await self.client.get("settings")).json()["mode"], "thinking")
        key = (await self.client.post("conversations", json={"title": "notes"})).json()["id"]
        path = f"conversations/{key}/memory"
        for text in ["local", "atualizado"]:
            self.assertEqual(
                (await self.client.put(path + "/context", json={"text": text})).status_code, 200
            )
        self.assertEqual((await self.client.get(path)).json(), {"context": "atualizado"})
        self.assertEqual((await self.client.delete(path + "/context")).status_code, 204)
        self.assertEqual((await self.client.get(path)).json(), {})
        self.assertEqual(self.calls, [])

    async def test_ordered_upload_and_cancellation(self):
        await self.login()
        self.app.state.runtime = replace(self.rt, provider=self.mock)
        sample = b"%PDF-" + b"x" * (8 * 1024**2)
        files = {"file": ("sample.pdf", sample, "application/pdf")}
        ok = await self.client.post("files", files=files)
        self.assertEqual(ok.status_code, 201, ok.text)
        self.assertEqual(sum(path.endswith("/parts") for _, path in self.calls), 2)
        self.quota = True
        failed = await self.client.post("files", files=files)
        self.assertEqual(failed.status_code, 502, failed.text)
        self.assertEqual(self.calls[-1], ("POST", "/v1/uploads/upload_1/cancel"))

    async def test_stale_worker_result_does_not_replace_cancellation(self):
        await self.login()
        task = (
            await self.client.post("tasks", json={"kind": "tool_plan", "goal": "Tempo amanhã"})
        ).json()
        path = "tasks/" + task["id"]
        await self.client.patch(path, json={"action": "approve"})
        job = await claim(self.rt)
        if not job:
            self.fail("queue empty")
        self.assertIsNone(await claim(self.rt))
        await self.client.patch(path, json={"action": "cancel"})
        await process(self.rt, job)
        row = (await self.client.get("tasks")).json()[0]
        self.assertEqual(row["state"], "cancelled")
        self.assertIsNone(row["result"])
