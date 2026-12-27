import asyncio
from datetime import UTC, datetime, timedelta
from time import perf_counter
from unittest.mock import patch
from uuid import uuid4

from sqlalchemy import select, update

from app.infra.identity_models import Outbox, PendingSignup
from app.infra.models import Account, Email
from app.services.identity.limits import MINIMUM_SECONDS
from app.services.identity.registration import VERSION
from app.services.identity.sessions import digest
from app.services.mail_delivery import send_next
from tests.test_platform import PlatformFixture


class PublicEnrollment(PlatformFixture):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.rt.cfg.mail_backend = "test"
        self.email = self.name + "@example.org"
        self.body = {
            "email": self.email,
            "full_name": "Teste de Cadastro",
            "password": self.password,
            "accept_terms": True,
            "read_privacy": True,
            "version": VERSION,
        }
        self.mail = {}
        self.enterContext(
            patch(
                "app.infra.mail.deliver",
                side_effect=lambda cfg, email, purpose, token: self.mail.update(
                    {(email, purpose): token}
                ),
            )
        )

    async def take(self, email, purpose):
        for _ in range(50):
            if (email, purpose) in self.mail:
                break
            if not await send_next(self.rt):
                break
        return {"purpose": purpose, "token": self.mail.pop((email, purpose))}

    async def test_registration(self):
        path = "auth/registration/start"
        self.assertEqual(
            (await self.client.get("auth/options")).json()["registration_mode"], "public"
        )
        for change in [
            {"email": "invalid"},
            {"password": "short"},
            {"admin": True},
            {"accept_terms": False},
            {"version": "old"},
        ]:
            self.assertEqual(
                (await self.client.post(path, json={**self.body, **change})).status_code, 422
            )
        start = perf_counter()
        r = await self.client.post(path, json=self.body)
        self.assertGreaterEqual(perf_counter() - start, MINIMUM_SECONDS["signup"] - 0.005)
        self.assertEqual(r.status_code, 202)
        self.assertEqual(
            (await self.client.post("auth/verification/resend", json={"email": self.email})).text,
            r.text,
        )
        async with self.rt.db() as db:
            self.assertIsNone(
                await db.scalar(select(Email).where(Email.comparison_key == self.email))
            )
            signup = await db.scalar(
                select(PendingSignup).where(PendingSignup.address == self.email)
            )
            assert signup
            self.assertNotIn(self.password, signup.password_hash)
        proof = await self.take(self.email, "signup")
        key = self.client.cookies.get("ia_enrollment")
        self.client.cookies.clear()
        exchange = "auth/challenges/exchange"
        self.assertEqual((await self.client.post(exchange, json=proof)).status_code, 400)
        assert key
        self.client.cookies.set("ia_enrollment", key)
        response = await self.client.post(exchange, json=proof)
        self.assertEqual(response.status_code, 200)
        self.assertEqual((await self.client.post(exchange, json=proof)).status_code, 400)
        self.client.headers["X-CSRF-Token"] = response.json()["csrf"]
        final = "auth/registration/complete"
        inputs = [{"request_id": str(uuid4())} for _ in range(2)]
        responses = await asyncio.gather(*(self.client.post(final, json=data) for data in inputs))
        self.assertEqual(sorted(x.status_code for x in responses), [201, 400])
        self.assertEqual(
            (
                await self.client.post(final, json=inputs[int(responses[1].status_code == 201)])
            ).status_code,
            201,
        )
        async with self.rt.db() as db:
            self.assertIsNone(
                await db.scalar(select(PendingSignup).where(PendingSignup.address == self.email))
            )
        self.assertEqual((await self.client.get("auth/session")).status_code, 401)
        login = await self.client.post(
            "auth/login", json={"identifier": self.email, "password": self.password}
        )
        self.assertEqual(login.status_code, 200)
        self.assertTrue(login.json()["username"].startswith("orion_"))
        self.assertEqual((await self.client.post(path, json=self.body)).text, r.text)

    async def test_race_expiry_and_switch(self):
        path = "auth/registration/start"
        a, b = await asyncio.gather(*(self.client.post(path, json=self.body) for _ in range(2)))
        self.assertEqual((a.status_code, a.text), (202, b.text))
        async with self.rt.db.begin() as db:
            self.assertEqual(
                len((await db.scalars(select(Outbox).where(Outbox.address == self.email))).all()), 1
            )
            await db.execute(
                update(PendingSignup)
                .where(PendingSignup.address == self.email)
                .values(expires_at=datetime.now(UTC) - timedelta(seconds=1))
            )
        for _ in range(40):
            if not await send_next(self.rt):
                break
        self.assertNotIn((self.email, "signup"), self.mail)
        self.rt.cfg.registration_enabled = False
        self.assertEqual((await self.client.post(path, json=self.body)).status_code, 403)
        self.assertEqual(
            (
                await self.client.post(
                    "auth/registration/complete", json={"request_id": str(uuid4())}
                )
            ).status_code,
            403,
        )

    async def test_login_window_precedes_credential_check(self):
        key = "ia:v1:limit:login:" + digest(self.name)
        await self.rt.redis.set(key, "10", ex=60)
        with patch("app.api.auth.matches") as verify:
            response = await self.client.post(
                "auth/login", json={"identifier": self.name, "password": self.password}
            )
            self.assertEqual(response.status_code, 429)
            verify.assert_not_called()
        self.assertTrue(0 < await self.rt.redis.ttl(key) <= 60)
        self.assertEqual((await self.client.get("auth/session")).status_code, 401)

    async def test_username(self):
        await self.login()

        async def rename(value):
            return await self.client.patch("me/username", json={"username": value, "confirm": True})

        self.assertEqual((await rename("teste")).status_code, 403)

        async def reauth():
            r = await self.client.post(
                "auth/reauthenticate", json={"purpose": "username", "password": self.password}
            )
            self.client.headers["X-CSRF-Token"] = r.json()["csrf"]

        await reauth()
        for invalid in [1, "true", False]:
            request = {"username": "newname", "confirm": invalid}
            self.assertEqual(
                (await self.client.patch("me/username", json=request)).status_code, 422
            )
        self.assertEqual((await rename("Admin")).status_code, 422)
        value = "user" + self.name[:10]
        self.assertEqual((await rename(value.upper())).json()["username"], value)
        await reauth()
        self.assertEqual((await rename("outronome")).status_code, 409)
        async with self.rt.db() as db:
            self.assertEqual(
                await db.scalar(select(Account.id).where(Account.username == value)),
                self.account.id,
            )
