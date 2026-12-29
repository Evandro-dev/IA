import asyncio
from datetime import UTC, datetime
from time import perf_counter
from unittest.mock import patch

from app.db.models import Email
from app.services.identity.limits import MINIMUM_SECONDS
from app.services.mail.delivery import send_next
from tests.test_platform import PlatformFixture


class RecoveryTests(PlatformFixture):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.rt.cfg.mail_backend = "test"
        self.email = self.name + "@example.org"
        self.alt = "alt" + self.email
        self.mail = {}
        self.enterContext(
            patch(
                "app.infra.mail.smtp.deliver",
                side_effect=lambda cfg, email, purpose, token: self.mail.update(
                    {(email, purpose): token}
                ),
            )
        )
        await self.login()

    async def reauth(self):
        response = await self.client.post(
            "auth/reauthenticate", json={"purpose": "recovery", "password": self.password}
        )
        self.assertEqual(response.status_code, 200)
        self.client.headers["X-CSRF-Token"] = response.json()["csrf"]

    async def drain(self):
        for _ in range(50):
            if not await send_next(self.rt):
                return

    async def verify(self, purpose):
        await self.drain()
        proof = {"purpose": purpose, "token": self.mail.pop((self.alt, purpose))}
        result = await self.client.post("auth/challenges/exchange", json=proof)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(
            (await self.client.post("auth/challenges/exchange", json=proof)).status_code, 400
        )
        return result.json()["csrf"]

    async def enroll(self):
        async with self.rt.db.begin() as db:
            db.add(
                Email(
                    account_id=self.account.id,
                    address=self.email,
                    comparison_key=self.email,
                    verified_at=datetime.now(UTC),
                )
            )
        path = "me/recovery"
        body = {"email": self.alt}
        self.assertEqual((await self.client.post(path + "/start", json=body)).status_code, 403)
        await self.reauth()
        self.assertEqual(
            (await self.client.post(path + "/start", json={"email": self.email})).status_code, 422
        )
        self.assertEqual((await self.client.post(path + "/start", json=body)).status_code, 202)
        self.assertIsNone((await self.client.get(path)).json()["email"])
        proof = {"proof_csrf": await self.verify("recovery")}
        self.assertEqual((await self.client.post(path + "/complete", json=proof)).status_code, 403)
        await self.reauth()
        attempts = await asyncio.gather(
            *(self.client.post(path + "/complete", json=proof) for _ in range(2))
        )
        self.assertEqual(sorted(x.status_code for x in attempts), [204, 403])
        self.assertEqual((await self.client.get(path)).json()["email"], self.alt)

    async def test_reset_alternate(self):
        await self.enroll()
        result = await self.client.post(
            "auth/login", json={"identifier": self.alt, "password": self.password}
        )
        self.assertEqual(result.status_code, 401)
        path = "auth/password/forgot"
        responses = [
            await self.client.post(path, json={"email": addr, "alternate": True})
            for addr in [self.alt, self.email]
        ]
        self.assertEqual(
            (responses[0].status_code, responses[0].content), (202, responses[1].content)
        )
        self.assertEqual(
            (
                await self.client.post(path, json={"email": self.email, "destination": self.alt})
            ).status_code,
            422,
        )
        self.client.headers["X-CSRF-Token"] = await self.verify("reset")
        body = {"password": self.password + "1", "confirmation": self.password + "1"}
        self.assertEqual(
            (await self.client.post("auth/password/reset", json=body)).status_code, 204
        )
        self.assertEqual((await self.client.get("auth/session")).status_code, 401)
        await self.drain()
        for target in (self.email, self.alt):
            self.assertIn((target, "password_changed"), self.mail)

    async def test_remove_and_invalidate(self):
        await self.enroll()
        await self.client.post(
            "auth/password/forgot", json={"email": self.email, "alternate": True}
        )
        grant = await self.verify("reset")
        await self.reauth()
        self.assertEqual((await self.client.delete("me/recovery")).status_code, 204)
        self.assertIsNone((await self.client.get("me/recovery")).json()["email"])
        self.client.headers["X-CSRF-Token"] = grant
        self.assertEqual(
            (
                await self.client.post(
                    "auth/password/reset",
                    json={"password": self.password, "confirmation": self.password},
                )
            ).status_code,
            400,
        )

    async def test_neutral_time_floor_for_all_channels(self):
        await self.enroll()
        replies = set()
        for email, alternate in [
            (self.alt, False),
            (self.email, True),
            (self.email, True),  # destination in cooldown
            ("missing" + self.alt, True),
        ]:
            start = perf_counter()
            response = await self.client.post(
                "auth/password/forgot", json={"email": email, "alternate": alternate}
            )
            self.assertGreaterEqual(perf_counter() - start, MINIMUM_SECONDS["recovery"] - 0.005)
            self.assertEqual(response.status_code, 202)
            replies.add(response.content)
        self.assertEqual(len(replies), 1)

    async def test_primary_required(self):
        await self.reauth()
        self.assertEqual(
            (await self.client.post("me/recovery/start", json={"email": self.alt})).status_code, 422
        )
        self.assertEqual((await self.client.delete("me/recovery")).status_code, 409)
