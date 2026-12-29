import unittest
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from argon2 import PasswordHasher
from sqlalchemy import select

from app.core.principal import Principal
from app.db.models import Account, Session
from app.domain.exceptions import Fault
from app.schemas.ai.responses import FirstTurn
from app.schemas.identity.auth import Identity, Login
from app.services.ai.stream import start_stream
from app.services.identity.credentials import hasher, validate
from tests.test_platform import PlatformFixture


class Policy(unittest.TestCase):
    def test_no_trim_and_validation(self):
        p = "   segredo comprido   "
        self.assertEqual(
            Login.model_validate({"username": "test", "password": p}).password.get_secret_value(), p
        )
        self.assertEqual(validate(p, p), p)
        self.assertEqual(validate("á" * 15 + "z", "á" * 15 + "z"), "á" * 15 + "z")
        for bad in ("123456789012345", "x" * 256, "a" * 256 + "b", "123"):
            with self.assertRaises(Fault):
                validate(bad, bad)


class IdentityTests(PlatformFixture):
    async def test_legacy_and_rotation(self):
        password = "  " + self.password + "  "
        async with self.rt.db.begin() as db:
            a = await db.get(Account, self.account.id)
            assert a
            a.password_hash = hasher.hash(password)
            a.preferences = {"custom": True}
        bad = await self.client.post(
            "auth/login", json={"username": self.name, "password": self.password}
        )
        self.assertEqual(bad.status_code, 401)
        self.password = password
        await self.login()
        original = self.client.cookies["ia_session"]
        await self.login()
        self.assertNotEqual(self.client.cookies["ia_session"], original)
        self.assertEqual((await self.client.get("auth/session")).json()["id"], str(self.account.id))
        self.assertEqual(
            (await self.client.put("settings", json={"mode": "fast"})).status_code, 200
        )
        async with self.rt.db.begin() as db:
            a = await db.get(Account, self.account.id)
            assert a
            self.assertEqual(a.preferences, {"mode": "fast", "custom": True})
            s = (await db.scalars(select(Session).where(Session.owner == a.id))).one()
            s.last_seen_at = datetime.now(UTC) - timedelta(minutes=61)
        self.assertEqual((await self.client.get("auth/session")).status_code, 401)

    async def test_upgrade_verified_legacy_hash(self):
        self.password = "  " + self.password + "  "
        previous = PasswordHasher(time_cost=2).hash(self.password)
        async with self.rt.db.begin() as db:
            a = await db.get(Account, self.account.id)
            assert a
            a.password_hash = previous
        await self.login()
        async with self.rt.db() as db:
            a = await db.get(Account, self.account.id)
            assert a
            self.assertNotEqual(a.password_hash, previous)
            self.assertFalse(hasher.check_needs_rehash(a.password_hash))
            self.assertEqual(a.password_policy, "legacy")
            self.assertTrue(hasher.verify(a.password_hash, self.password))

    async def test_revocation_stops_mock_stream(self):
        await self.login()
        self.rt.cfg.ai_provider = "mock"
        async with self.rt.db() as db:
            sid = await db.scalar(select(Session.id).where(Session.owner == self.account.id))
        assert sid
        me = Identity.model_validate((await self.client.get("auth/session")).json())
        stream = await start_stream(
            self.rt,
            Principal(self.account.id, sid, me),
            None,
            FirstTurn(text="/lento", request_id=uuid4()),
        )
        self.assertIn(b"ready", await anext(stream))
        self.assertIn(b"event: activity", await anext(stream))
        self.assertEqual((await self.client.delete("auth/session")).status_code, 204)
        rest = b"".join([part async for part in stream])
        self.assertIn(b"event: error", rest)
        self.assertIn(b"unauthorized", rest)
        self.assertNotIn(b"event: completed", rest)
        self.assertFalse(self.calls)

    async def test_device_and_profile_are_private(self):
        await self.login()
        profile = (await self.client.get("me")).json()
        self.assertEqual(profile["status"], "active")
        body = {"version": 0, "full_name": "Pessoa", "admin": True}
        self.assertEqual((await self.client.patch("me", json=body)).status_code, 422)
        self.assertEqual(
            (await self.client.patch("me", json={"version": 0, "full_name": "   "})).status_code,
            422,
        )
        async with self.rt.db.begin() as db:
            other = Account(username=uuid4().hex, password_hash="unused")
            db.add(other)
            await db.flush()
            remote = Session(
                owner=other.id,
                csrf=uuid4().hex,
                digest=uuid4().hex,
                expires_at=datetime.now(UTC) + timedelta(hours=2),
            )
            db.add(remote)
            await db.flush()
            remote_id = remote.id
        sessions = (await self.client.get("me/sessions")).json()
        self.assertEqual(len(sessions), 1)
        current = sessions[0]
        self.assertEqual(current["method"], "password")
        self.assertTrue(current["current"])
        self.assertLess(current["idle_expires_at"], current["expires_at"])
        self.assertNotIn("csrf", current)
        self.assertEqual((await self.client.delete(f"me/sessions/{remote_id}")).status_code, 404)
        async with self.rt.db() as db:
            self.assertIsNotNone(await db.get(Session, remote_id))
        self.assertEqual((await self.client.get("auth/session")).status_code, 200)

    async def test_disabled(self):
        await self.login()
        async with self.rt.db.begin() as db:
            a = await db.get(Account, self.account.id)
            assert a
            a.status = "disabled"
        self.assertEqual((await self.client.get("auth/session")).status_code, 401)
        self.assertEqual(
            (
                await self.client.post(
                    "auth/login", json={"username": self.name, "password": self.password}
                )
            ).status_code,
            401,
        )

    async def test_keep_current_and_invalidate_other_browser(self):
        self.assertIsNone((await self.client.get("auth/session?optional=true")).json())
        self.client.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0) Chrome/120.0 Edg/120.0"
        await self.login()
        old = self.client.cookies["ia_session"]
        self.client.cookies.clear()
        self.client.headers["User-Agent"] = "Mozilla/5.0 (iPhone) CriOS/120 Safari/600"
        await self.login()
        sessions = (await self.client.get("me/sessions")).json()
        self.assertEqual([s["client"] for s in sessions], ["Chrome · iOS", "Edge · Windows"])
        path = "me/sessions?keep_current=true"
        self.assertEqual((await self.client.delete(path)).status_code, 403)
        proof = await self.client.post(
            "auth/reauthenticate", json={"purpose": "sessions", "password": self.password}
        )
        self.client.headers["X-CSRF-Token"] = proof.json()["csrf"]
        self.assertEqual((await self.client.delete(path)).status_code, 204)
        self.assertEqual((await self.client.delete(path)).status_code, 403)
        self.assertEqual(len((await self.client.get("me/sessions")).json()), 1)
        self.client.cookies.clear()
        self.client.cookies.set("ia_session", old)
        guest = await self.client.get("auth/session?optional=true")
        self.assertEqual(guest.status_code, 200)
        self.assertIsNone(guest.json())
        self.assertEqual((await self.client.get("auth/session")).status_code, 401)
        self.assertEqual((await self.client.get("me/sessions")).status_code, 401)

    async def test_different_browser_and_os_revoke_exact_session(self):
        self.client.headers["User-Agent"] = "Mozilla/5.0 (Macintosh) Chrome/123"
        await self.login()
        self.client.headers["User-Agent"] = "Mozilla/5.0 (Macintosh) Chrome/128"
        self.assertEqual((await self.client.get("auth/session")).status_code, 200)
        self.client.headers["User-Agent"] = "Mozilla/5.0 (Android) Firefox/60"
        self.assertEqual((await self.client.get("auth/session")).status_code, 401)
        self.client.headers["User-Agent"] = "Mozilla/5.0 (Macintosh) Chrome/123"
        self.assertEqual((await self.client.get("auth/session")).status_code, 401)
        self.client.cookies.clear()
        await self.login()
        events = (await self.client.get("me/security-events")).json()
        self.assertEqual([e["event"] for e in events], ["login", "session.client_changed", "login"])
        self.assertEqual(set(events[0]), {"event", "created_at"})

    async def test_legacy_missing_last_seen_does_not_skip_idle_limit(self):
        await self.login()
        async with self.rt.db.begin() as db:
            session = await db.scalar(select(Session).where(Session.owner == self.account.id))
            assert session
            session.last_seen_at = None
            session.created_at = datetime.now(UTC) - timedelta(
                minutes=self.rt.cfg.session_idle_minutes + 1
            )
        self.assertEqual((await self.client.get("auth/session")).status_code, 401)
