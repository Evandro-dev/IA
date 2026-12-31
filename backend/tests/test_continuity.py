import asyncio
import json
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from uuid import UUID, uuid4

from sqlalchemy import func, select, update

from app.core.config import Settings
from app.db.models import Account, Message, Resource, Run, Session, Summary, Task
from app.services.ai.context import clip
from app.services.jobs import claim, maintain, process
from app.services.storage.objects import path_of
from tests.test_platform import PlatformFixture


class Modes(TestCase):
    def test_cannot_mix(self):
        with self.assertRaises(ValueError):
            Settings(
                ai_provider="mock",
                work_mode="production",
                origins=["https://localhost"],
                database_url="test",
                redis_url="test",
            )
        with self.assertRaises(ValueError):
            Settings(ai_provider="mock", openai_enabled=True, openai_api_key="fixture")

    def test_utf8_budget(self):
        self.assertEqual(clip("ação", 4), "aç")


class Continuity(PlatformFixture):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.sim = replace(
            self.rt,
            cfg=self.rt.cfg.model_copy(update={"ai_provider": "mock", "objects_dir": self.root}),
        )
        self.app.state.runtime = self.sim
        await self.login()

    async def turn(self, text, chat=None, **kwargs):
        path = "conversations/" + (chat + "/" if chat else "") + "responses"
        response = await self.client.post(
            path, json={"request_id": str(uuid4()), "text": text, **kwargs}
        )
        self.assertEqual(response.status_code, 200, response.text)
        data = [
            json.loads(line[6:]) for line in response.text.splitlines() if line.startswith("data: ")
        ]
        return data[0]["conversation_id"], "".join(o.get("text", "") for o in data), data[-1]

    async def upload(self, content=b"sample"):
        result = await self.client.post(
            "files", files={"file": ("notes.txt", content, "text/plain")}
        )
        self.assertEqual(result.status_code, 201, result.text)
        return result.json()["id"]

    async def test_atomic_first_and_history(self):
        req = str(uuid4())
        self.assertEqual((await self.client.get("conversations")).json(), [])
        missing = await self.client.post(
            "conversations/responses",
            json={"text": "fail", "attachments": [str(uuid4())], "request_id": req},
        )
        self.assertEqual(missing.status_code, 404)
        self.assertEqual((await self.client.get("conversations")).json(), [])
        chat, answer, end = await self.turn("Resposta sobre compilações", request_id=req)
        self.assertIn("Simulação local", answer)
        self.assertTrue(end["simulated"])
        self.assertEqual((await self.client.get("runs/" + req)).json()["id"], chat)
        self.assertEqual(
            (
                await self.client.post(
                    "conversations/responses", json={"text": "x", "request_id": req}
                )
            ).status_code,
            409,
        )
        path = "conversations/" + chat
        self.assertEqual(
            (await self.client.patch(path, json={"title": "Outro", "pinned": True})).json()["id"],
            chat,
        )
        self.assertTrue((await self.client.get(path)).json()["pinned"])
        self.assertEqual(
            len((await self.client.get("conversations", params={"q": "compilação"})).json()), 1
        )
        await self.client.patch(path, json={"archived": True})
        self.assertEqual((await self.client.get("conversations")).json(), [])
        self.assertEqual(len((await self.client.get("conversations?q=Outro")).json()), 1)
        self.assertEqual(len((await self.client.get("conversations?state=archived")).json()), 1)
        await self.client.patch(path, json={"archived": False})
        chat2, _, _ = await self.turn("Segundo")
        self.assertEqual(
            (await self.client.get("conversations?limit=1&cursor=" + chat)).json()[0]["id"], chat2
        )
        history = (await self.client.get(path + "/messages?limit=1")).json()
        self.assertEqual(history[0]["role"], "assistant")
        self.assertEqual(
            (await self.client.get(path + "/messages?before=" + history[0]["id"])).json()[0][
                "role"
            ],
            "user",
        )
        self.assertEqual((await self.client.delete(path)).status_code, 204)
        self.assertEqual((await self.client.get(path)).status_code, 404)
        self.assertEqual((await self.client.get("conversations?q=Outro")).json(), [])
        self.assertEqual(
            (
                await self.client.post(
                    "conversations/responses", json={"text": "x", "request_id": req}
                )
            ).status_code,
            404,
        )
        self.assertEqual(self.calls, [])

    async def test_scopes_and_move(self):
        project = (await self.client.post("projects", json={"title": "A"})).json()["id"]
        for url, txt in [
            ("memory/idioma", "global"),
            ("memory/idioma?project_id=" + project, "projeto"),
        ]:
            self.assertEqual((await self.client.put(url, json={"text": txt})).status_code, 200)
        chat, answer, _ = await self.turn("idioma", project_id=project)
        self.assertIn("idioma: projeto", answer)
        self.assertNotIn("idioma: global", answer)
        route = "conversations/" + chat
        item = route + "/memory/idioma"
        await self.client.put(item, json={"text": "privado"})
        self.assertIn("idioma: privado", (await self.turn("idioma", chat))[1])
        self.assertEqual(
            (await self.client.put(item, json={"text": "outra", "version": 0})).status_code, 409
        )
        await self.client.delete(item)
        await self.client.patch(route, json={"project_id": None})
        answer = (await self.turn("idioma", chat))[1]
        self.assertIn("idioma: global", answer)
        self.assertNotIn("privado", answer)
        self.assertNotIn("projeto", answer)
        await self.client.delete("memory/idioma")
        self.assertNotIn("idioma:", (await self.turn("idioma", chat))[1])
        await self.client.put(item, json={"text": "exclusivo"})
        await self.client.delete(route)
        self.assertEqual((await self.client.get(route + "/memory")).status_code, 404)
        self.assertNotIn("exclusivo", (await self.turn("idioma"))[1])

    async def test_owner_boundary(self):
        chat, _, _ = await self.turn("invisivel")
        await self.client.put("memory/chave", json={"text": "privado"})
        name = uuid4().hex
        async with self.rt.db.begin() as db:
            db.add(Account(username=name, password_hash=self.account.password_hash))
        self.name = name
        await self.login()
        for path in ("", "/messages", "/memory"):
            self.assertEqual(
                (await self.client.get("conversations/" + chat + path)).status_code, 404
            )
        self.assertEqual((await self.client.get("conversations?q=invisivel")).json(), [])
        self.assertNotIn("privado", (await self.turn("chave"))[1])

    async def test_memory_refresh_rebuilds_gateway_input(self):
        self.app.state.runtime = replace(self.rt, provider=self.mock)
        chat, _, _ = await self.turn("primeira")
        await self.client.put("memory/idioma", json={"text": "português", "version": 0})
        await self.turn("idioma", chat)
        self.assertNotIn("previous_response_id", self.turns[-1])
        self.assertIn("idioma: português", self.turns[-1]["input"][0]["content"])
        await self.client.put("memory/idioma", json={"text": "espanhol", "version": 1})
        await self.turn("idioma", chat)
        self.assertIn("idioma: espanhol", self.turns[-1]["input"][0]["content"])
        await self.client.delete("memory/idioma?version=2")
        await self.turn("idioma", chat)
        self.assertNotIn("previous_response_id", self.turns[-1])
        self.assertNotIn("idioma:", str(self.turns[-1]["input"]))

    async def test_project_copy_survives_removal_and_is_scoped(self):
        project = (await self.client.post("projects", json={"title": "projeto"})).json()["id"]
        key = await self.upload()
        kept = (await self.client.post(f"files/{key}/keep", json={"project_id": project})).json()[
            "id"
        ]
        await self.client.delete("files/" + key)
        while job := await claim(self.sim):
            await process(self.sim, job)
        rejected = await self.client.post(
            "conversations/responses",
            json={"text": "arquivo", "attachments": [kept], "request_id": str(uuid4())},
        )
        self.assertEqual(rejected.status_code, 404)
        chat, _, _ = await self.turn("arquivo", project_id=project, attachments=[kept])
        await self.client.delete("conversations/" + chat)
        while job := await claim(self.sim):
            await process(self.sim, job)
        self.assertEqual((await self.client.get(f"files/{kept}/content")).content, b"sample")
        self.assertEqual((await self.client.delete("projects/" + project)).status_code, 409)

    async def test_expired_reference_rebuilds_once(self):
        self.app.state.runtime = replace(self.rt, provider=self.mock)
        chat, _, _ = await self.turn("Salvar ordem inicial")
        self.expire = True
        await self.turn("Agora explique", chat)
        self.assertEqual(len(self.turns), 3)
        self.assertIn("previous_response_id", self.turns[1])
        self.assertEqual(len(self.turns[1]["input"]), 1)
        retry = self.turns[-1]
        self.assertNotIn("previous_response_id", retry)
        self.assertNotIn("conversation", retry)
        self.assertEqual([v["role"] for v in retry["input"]], ["user", "assistant", "user"])
        self.assertEqual(retry["input"][0]["content"], "Salvar ordem inicial")
        self.assertEqual(retry["instructions"], self.turns[0]["instructions"])
        self.assertEqual(
            len((await self.client.get("conversations/" + chat + "/messages")).json()), 4
        )

    async def test_offline_failure_and_usage(self):
        for command, code in [("/erro", "mock"), ("/saldo", "quota"), ("/timeout", "timeout")]:
            chat, _, end = await self.turn(command)
            self.assertEqual(end["code"], code)
            rows = (await self.client.get("conversations/" + chat + "/messages")).json()
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["state"], "failed")
        _, _, last = await self.turn("/fontes")
        self.assertIn("simulada", last["sources"][0]["label"])
        self.assertEqual(self.calls, [])
        async with self.rt.db() as db:
            self.assertEqual(
                await db.scalar(select(Session.calls).where(Session.owner == self.account.id)), 0
            )
            self.assertEqual(
                await db.scalar(
                    select(func.sum(Run.input_tokens)).where(Run.owner == self.account.id)
                ),
                0,
            )

    async def test_storage_retention_and_shared_copy(self):
        key = await self.upload()
        path = f"files/{key}"
        keep = (await self.client.post(path + "/keep", json={})).json()["id"]
        chat, _, end = await self.turn("/artefato", attachments=[key])
        artifact = end["files"][0]["id"]
        self.assertIn("Artefato", (await self.client.get(f"files/{artifact}/content")).text)
        other, _, _ = await self.turn("nova", attachments=[keep])
        await self.client.delete("conversations/" + chat)
        while job := await claim(self.sim):
            await process(self.sim, job)
        self.assertEqual((await self.client.get(path + "/content")).status_code, 404)
        self.assertEqual((await self.client.get(f"files/{keep}/content")).content, b"sample")
        data = (await self.client.get("files/storage/usage")).json()
        self.assertEqual(data["used"], 6, data)
        self.assertEqual(len(data["files"]), 2)
        self.assertTrue(all(f["expires_at"] is None for f in data["files"]))
        self.assertEqual(self.calls, [])
        await self.client.delete("conversations/" + other)
        await self.client.delete("files/" + keep)
        while job := await claim(self.sim):
            await process(self.sim, job)
        self.assertEqual((await self.client.get("files/storage/usage")).json()["used"], 0)

    async def test_session_revoked_during_upload(self):
        from app.services.storage.files import inspect_text

        async def revoke(file):
            await inspect_text(file)
            self.assertEqual((await self.client.delete("auth/session")).status_code, 204)

        with patch("app.services.storage.files.inspect_text", side_effect=revoke):
            result = await self.client.post(
                "files", files={"file": ("upload.txt", b"private", "text/plain")}
            )
        self.assertEqual(result.status_code, 401)
        async with self.rt.db() as db:
            self.assertIsNone(
                await db.scalar(select(Resource.id).where(Resource.owner == self.account.id))
            )
        self.assertFalse([p for p in self.root.rglob("*") if p.is_file()])
        self.assertEqual(self.calls, [])

    async def test_storage_categories_all_pages(self):
        async with self.rt.db.begin() as db:
            other = Account(username=uuid4().hex, password_hash="unused")
            db.add(other)
            await db.flush()
            for i in range(55):
                is_image = i >= 51
                db.add(
                    Resource(
                        owner=other.id if i == 54 else self.account.id,
                        name=f"fixture{i}",
                        kind="file",
                        mime="image/png" if is_image else "text/plain",
                        size=11 if is_image else 5,
                        digest=f"{min(i, 52):064x}",
                        remote=uuid4().hex,
                        deleting=i == 50,
                    )
                )
        path = "files/storage/usage"
        data = (await self.client.get(path)).json()
        self.assertTrue(data["has_more"])
        self.assertEqual(data["used"], 277)
        self.assertEqual(data["pending"], 5)
        self.assertEqual(data["categories"]["images"], {"count": 2, "links": 3, "bytes": 22})
        images = (await self.client.get(path + "?category=images")).json()
        self.assertEqual(len(images["files"]), 3)
        self.assertNotIn("fixture54", {f["name"] for f in images["files"]})
        self.assertFalse(images["has_more"])
        files = (await self.client.get(path + "?category=files")).json()
        self.assertFalse(files["has_more"])
        self.assertEqual(len(files["files"]), 50)
        self.assertEqual(files["used"], images["used"])
        self.assertEqual((await self.client.get(path + "?category=x")).status_code, 422)

    async def test_integrity_quota_and_expiration(self):
        self.app.state.runtime = replace(
            self.sim, cfg=self.sim.cfg.model_copy(update={"storage_user_mib": 1})
        )
        f = await self.upload(b"abc")
        res = await self.client.post(
            "files", files={"file": ("big.txt", b"x" * 1024**2, "text/plain")}
        )
        self.assertEqual(res.status_code, 507, res.text)
        async with self.rt.db.begin() as db:
            row = await db.get(Resource, UUID(f))
            assert row
            p = await asyncio.to_thread(path_of, self.sim.cfg, row)
            await asyncio.to_thread(p.write_bytes, b"456")
        self.assertEqual((await self.client.get("files/" + f + "/content")).status_code, 409)
        async with self.rt.db.begin() as db:
            row = await db.get(Resource, UUID(f))
            assert row
            row.expires_at = datetime.now(UTC) - timedelta(seconds=5)
        self.assertEqual((await self.client.get(f"files/{f}/content")).status_code, 404)
        self.assertEqual((await self.client.post(f"files/{f}/keep", json={})).status_code, 404)
        before = (await self.client.get("files/storage/usage")).json()
        self.assertEqual((before["used"], before["pending"], before["files"]), (3, 3, []))
        await maintain(self.sim)
        while job := await claim(self.sim):
            await process(self.sim, job)
        self.assertFalse(await asyncio.to_thread(p.exists))

    async def test_global_limit_and_disk_reserve_keep_existing_file(self):
        from types import SimpleNamespace

        f = await self.upload(b"protegido")
        await self.client.post(f"files/{f}/keep", json={})
        self.app.state.runtime = replace(
            self.sim, cfg=self.sim.cfg.model_copy(update={"storage_total_mib": 1})
        )
        rejected = await self.client.post(
            "files", files={"file": ("big.txt", b"a" * (1024**2 + 1), "text/plain")}
        )
        self.assertEqual(rejected.status_code, 507)
        self.assertEqual(rejected.json()["code"], "quota_storage")
        with patch(
            "app.services.storage.objects.shutil.disk_usage", return_value=SimpleNamespace(free=1)
        ):
            rejected = await self.client.post(
                "files", files={"file": ("new.txt", b"abc", "text/plain")}
            )
        self.assertEqual(rejected.status_code, 507)
        self.assertEqual(rejected.json()["code"], "disk")
        self.assertEqual((await self.client.get(f"files/{f}/content")).content, b"protegido")

    async def test_remote_success_then_interruption_before_local_commit(self):
        rt = replace(self.rt, provider=self.mock)
        self.app.state.runtime = rt
        key = await self.upload()
        await self.client.delete("files/" + key)
        job = await claim(rt)
        assert job
        with (
            patch("app.services.jobs.unlink_last", side_effect=OSError("interrupted")),
            self.assertRaises(OSError),
        ):
            await process(rt, job)
        self.assertEqual(self.calls.count(("DELETE", "/v1/files/file_1")), 1)
        self.deleted_remotely = True
        async with rt.db.begin() as db:
            self.assertIsNotNone(await db.get(Resource, UUID(key)))
            await db.execute(update(Task).where(Task.id == job.id).values(available_at=func.now()))
        retry = await claim(rt)
        assert retry
        await process(rt, retry)
        self.assertEqual(self.calls.count(("DELETE", "/v1/files/file_1")), 2)
        async with rt.db() as db:
            self.assertIsNone(await db.get(Resource, UUID(key)))
            self.assertEqual(await db.scalar(select(Task.state).where(Task.id == job.id)), "done")

    async def test_interrupted_cleanup_is_recoverable(self):
        self.app.state.runtime = replace(self.rt, provider=self.mock)
        key = await self.upload()
        self.assertEqual((await self.client.delete("files/" + key)).status_code, 202)
        job = await claim(self.rt)
        assert job
        await process(self.rt, job)
        pending = (await self.client.get("tasks/maintenance")).json()
        self.assertEqual(pending[0]["failure"], "ai_disabled")
        self.assertEqual(
            (await self.client.post("tasks/maintenance/" + str(job.id) + "/retry")).status_code, 200
        )
        for n in range(3):
            async with self.rt.db.begin() as db:
                await db.execute(
                    update(Task).where(Task.id == job.id).values(available_at=func.now())
                )
            job = await claim(self.rt)
            assert job
            with patch("app.services.jobs.delete_remote", side_effect=TimeoutError()):
                await process(self.app.state.runtime, job)
        pending = (await self.client.get("tasks/maintenance")).json()
        self.assertEqual(pending[0]["state"], "failed")
        self.assertEqual(pending[0]["attempts"], 3)
        await self.client.post("tasks/maintenance/" + str(job.id) + "/retry")
        job = await claim(self.rt)
        assert job
        await process(self.app.state.runtime, job)
        self.assertEqual((await self.client.get("tasks/maintenance")).json(), [])

    async def test_incremental_summary(self):
        chat, _, _ = await self.turn("primeira")
        async with self.rt.db.begin() as db:
            run = await db.scalar(select(Run).where(Run.conversation_id == UUID(chat)))
            assert run
            for i in range(25):
                db.add(
                    Message(
                        conversation_id=UUID(chat),
                        run_id=run.id,
                        role="user",
                        text="Decidido " + str(i),
                        details={},
                    )
                )
        self.assertIn("Resumo local disponível", (await self.turn("/contexto", chat))[1])
        async with self.rt.db.begin() as db:
            summary = await db.scalar(select(Summary).where(Summary.conversation_id == UUID(chat)))
            assert summary
            summary.version = 999
        await self.turn("/contexto", chat)
        async with self.rt.db() as db:
            self.assertNotEqual(
                await db.scalar(
                    select(Summary.version).where(Summary.conversation_id == UUID(chat))
                ),
                999,
            )
            self.assertEqual(
                await db.scalar(
                    select(func.count(Message.id)).where(Message.conversation_id == UUID(chat))
                ),
                31,
            )

    async def test_delete_during_stream(self):
        from app.core.principal import Principal
        from app.schemas.ai.responses import FirstTurn
        from app.schemas.identity.auth import Identity
        from app.services.ai.stream import start_stream

        async with self.rt.db() as db:
            session = await db.scalar(select(Session.id).where(Session.owner == self.account.id))
        assert session
        user = Principal(
            self.account.id,
            session,
            Identity(id=self.account.id, username=self.name, admin=False, csrf="test"),
        )
        f = await self.upload()
        stream = await start_stream(
            self.sim,
            user,
            None,
            FirstTurn(text="/lento", attachments=[UUID(f)], request_id=uuid4()),
        )
        chat = json.loads((await anext(stream)).split(b"data: ")[1])["conversation_id"]
        path = "conversations/" + chat
        self.assertEqual((await self.client.delete(path)).status_code, 204)
        self.assertEqual((await self.client.get(path)).status_code, 404)
        self.assertEqual((await self.client.get("files/" + f + "/content")).status_code, 404)
        self.assertEqual((await self.client.get("conversations?q=lento")).json(), [])
        self.assertIn(b"removed", await anext(stream))
        await stream.aclose()
        while job := await claim(self.sim):
            await process(self.sim, job)
        async with self.sim.db() as db:
            self.assertIsNone(
                await db.scalar(select(Message.id).where(Message.conversation_id == UUID(chat)))
            )
            self.assertIsNone(await db.get(Resource, UUID(f)))

    async def test_reject_unsafe_library_transfer_before_provider(self):
        from app.domain.exceptions import Fault
        from app.services.storage.transfers import prepare

        f = await self.upload()
        async with self.sim.db() as db:
            file = await db.get(Resource, UUID(f))
            assert file
            file.name = "falso.pdf"
            file.mime = "application/octet-stream"
        with self.assertRaises(Fault) as caught:
            await prepare(replace(self.sim, provider=self.mock), [file])
        self.assertEqual(caught.exception.code, "file_type")
        self.assertFalse(self.calls)

    async def test_reupload_authorized_local_copy(self):
        f = await self.upload()
        self.assertFalse(self.calls)
        self.app.state.runtime = replace(
            self.rt,
            provider=self.mock,
            cfg=self.rt.cfg.model_copy(update={"objects_dir": self.root}),
        )
        key, _, _ = await self.turn("um", attachments=[f])
        self.assertEqual(self.calls.count(("POST", "/v1/files")), 1)
        await self.turn("dois", key, attachments=[f])
        self.assertEqual(self.calls.count(("POST", "/v1/files")), 1)
        async with self.sim.db.begin() as db:
            await db.execute(
                update(Resource)
                .where(Resource.id == UUID(f))
                .values(remote_expires_at=datetime.now(UTC) - timedelta(minutes=5))
            )
        self.assertEqual((await self.client.get("files/" + f + "/content")).content, b"sample")
        await self.turn("tres", key, attachments=[f])
        self.assertEqual(self.calls.count(("POST", "/v1/files")), 2)
        self.assertEqual(self.turns[-1]["input"][-1]["content"][-1]["file_id"], "file_1")

    async def test_redis_unavailable_fails_closed(self):
        from redis.exceptions import ConnectionError as RedisDown

        with patch.object(type(self.rt.redis), "eval", side_effect=RedisDown()):
            self.assertEqual((await self.client.get("conversations")).status_code, 503)
            self.assertEqual(
                (
                    await self.client.post(
                        "conversations/responses", json={"text": "x", "request_id": str(uuid4())}
                    )
                ).status_code,
                503,
            )
        self.assertEqual((await self.client.get("conversations")).json(), [])

    async def test_orphan_and_safety(self):
        import os

        from app.services.storage.objects import reconcile

        f = await self.upload()
        async with self.sim.db() as db:
            file = await db.get(Resource, UUID(f))
            assert file
            path = await asyncio.to_thread(path_of, self.sim.cfg, file)
        orphan = path.parent / ("a" * 64)
        await asyncio.to_thread(orphan.write_bytes, b"orphan")
        for p in (orphan, path):
            await asyncio.to_thread(os.utime, p, (1000, 1000))
        self.assertEqual(await reconcile(self.sim), 1)
        self.assertTrue(await asyncio.to_thread(orphan.exists))
        self.assertEqual((await self.client.get("files/" + f + "/content")).content, b"sample")

    async def test_duplicate_click_concurrently(self):
        data = {"text": "único", "request_id": str(uuid4())}
        responses = await asyncio.gather(
            *(self.client.post("conversations/responses", json=data) for _ in range(2))
        )
        self.assertEqual(sorted(r.status_code for r in responses), [200, 409])
        self.assertEqual(len((await self.client.get("conversations")).json()), 1)

    async def test_concurrent_cleanup_and_recovery(self):
        f = await self.upload()
        await self.client.delete("files/" + f)
        jobs = [j for j in await asyncio.gather(claim(self.sim), claim(self.sim)) if j]
        self.assertEqual(len(jobs), 1)
        first = jobs[0]
        async with self.sim.db.begin() as db:
            await db.execute(
                update(Task).where(Task.id == first.id).values(available_at=func.now())
            )
        after = await claim(self.sim)
        assert after
        self.assertNotEqual(first.lease, after.lease)
        await process(self.sim, first)
        async with self.sim.db() as db:
            self.assertIsNotNone(await db.get(Resource, UUID(f)))
        await process(self.sim, after)
        async with self.sim.db() as db:
            self.assertIsNone(await db.get(Resource, UUID(f)))
