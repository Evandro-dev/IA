from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4

from sqlalchemy import select

from app.infra.identity_models import AccountDeletion
from app.infra.models import Account, Conversation, Resource, Run, Session, Task
from app.services.identity.deletion import last_admin
from app.services.identity.erasure import advance
from app.services.storage import path_of, sample
from tests.test_platform import PlatformFixture


class DeletionTests(PlatformFixture):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.rt.cfg.objects_dir = Path(self.enterContext(TemporaryDirectory()))
        await self.login()
        self.payload = {"confirmation": "EXCLUIR"}
        self.login_data = {"identifier": self.name, "password": self.password}

    async def recent(self):
        auth = await self.client.post(
            "auth/reauthenticate", json={"password": self.password, "purpose": "deletion"}
        )
        self.assertEqual(auth.status_code, 200)
        self.client.headers["X-CSRF-Token"] = auth.json()["csrf"]

    async def schedule(self):
        await self.recent()
        response = await self.client.post("me/deletion", json=self.payload)
        self.assertEqual(response.status_code, 202)
        due = datetime.fromisoformat(response.json()["due_at"])
        self.assertAlmostEqual((due - datetime.now(UTC)).total_seconds() / 86400, 30, places=3)

    async def test_requires_confirmation_and_protects_admin(self):
        self.assertEqual(
            (await self.client.post("me/deletion", json=self.payload)).status_code, 403
        )
        await self.recent()
        self.assertEqual(
            (await self.client.post("me/deletion", json={"confirmation": "sim"})).status_code, 422
        )
        with patch("app.services.identity.deletion.last_admin", return_value=True):
            self.assertEqual(
                (await self.client.post("me/deletion", json=self.payload)).status_code, 409
            )
        self.assertEqual((await self.client.get("auth/session")).status_code, 200)

    async def test_only_active_admin_counts(self):
        # All changes below are rolled back when the session closes.
        async with self.rt.db() as db:
            first = await db.get(Account, self.account.id)
            assert first
            self.assertFalse(await last_admin(db, first))
            others = await db.scalar(
                select(Account.id).where(Account.admin.is_(True), Account.status == "active")
            )
            first.admin = True
            await db.flush()
            self.assertEqual(await last_admin(db, first), others is None)
            second = Account(username=uuid4().hex, admin=True, status="active")
            db.add(second)
            await db.flush()
            self.assertFalse(await last_admin(db, first))
            second.status = "disabled"
            await db.flush()
            self.assertEqual(await last_admin(db, first), others is None)

    async def test_revocation_and_cancel(self):
        async with self.rt.db.begin() as db:
            db.add(Task(owner=self.account.id, kind="tool_plan", state="pending", payload={}))
            db.add(Run(owner=self.account.id, status="running", request_id=uuid4(), model="mock"))
        await self.schedule()
        self.assertFalse(await advance(self.rt, self.account.id))
        self.assertEqual((await self.client.get("auth/session")).status_code, 401)
        self.assertEqual(
            (await self.client.post("auth/login", json=self.login_data)).status_code, 401
        )
        async with self.rt.db() as db:
            self.assertIsNone(
                await db.scalar(select(Session).where(Session.owner == self.account.id))
            )
            self.assertEqual(
                await db.scalar(select(Task.state).where(Task.owner == self.account.id)),
                "cancelled",
            )
            self.assertEqual(
                await db.scalar(select(Run.status).where(Run.owner == self.account.id)),
                "interrupted",
            )
        path = "auth/deletion/cancel"
        self.assertEqual(
            (await self.client.post(path, json={**self.login_data, "password": "bad"})).status_code,
            401,
        )
        self.assertEqual((await self.client.post(path, json=self.login_data)).status_code, 204)
        self.assertEqual((await self.client.post(path, json=self.login_data)).status_code, 401)
        await self.login()

    async def test_retry_and_last_reference(self):
        owner = self.account.id
        async with self.rt.db.begin() as db:
            chat = Conversation(owner=owner, title="Exemplo")
            db.add(chat)
            await db.flush()
            item = await sample(db, self.rt.cfg, owner, chat.id)
            await sample(db, self.rt.cfg, owner, chat.id)
            file = path_of(self.rt.cfg, item)
        await self.schedule()
        async with self.rt.db.begin() as db:
            row = await db.get(AccountDeletion, owner)
            assert row
            row.due_at = datetime.now(UTC) - timedelta(seconds=1)
        self.assertEqual(
            (await self.client.post("auth/deletion/cancel", json=self.login_data)).status_code, 401
        )
        self.assertTrue(await advance(self.rt, owner))
        with (
            patch("app.services.identity.erasure.unlink_last", side_effect=OSError),
            self.assertRaises(OSError),
        ):
            await advance(self.rt, owner)
        self.assertTrue(await advance(self.rt, owner))
        self.assertTrue(file.exists())
        self.assertTrue(await advance(self.rt, owner))
        self.assertFalse(file.exists())
        self.assertTrue(await advance(self.rt, owner))
        self.assertFalse(await advance(self.rt, owner))
        async with self.rt.db() as db:
            self.assertIsNone(await db.get(Account, owner))
            self.assertIsNone(await db.scalar(select(Resource.id).where(Resource.owner == owner)))
            self.assertEqual(
                await db.scalar(
                    select(AccountDeletion.state).where(AccountDeletion.account_id == owner)
                ),
                "complete",
            )
        self.assertTrue((self.rt.cfg.objects_dir / ".retired" / owner.hex).is_file())
