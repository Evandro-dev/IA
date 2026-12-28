import asyncio
from datetime import UTC, datetime, timedelta
from unittest.mock import patch
from uuid import uuid4

from sqlalchemy import select, update

from app.infra.identity_models import Acceptance, Challenge, Outbox
from app.infra.models import Email
from app.services.identity.registration import VERSION
from app.services.identity.sessions import digest
from app.services.mail_delivery import send_next
from tests.test_platform import PlatformFixture


class RegistrationTests(PlatformFixture):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.email = self.name + "@example.org"
        self.rt.cfg.mail_backend = "test"
        self.mail = {}
        self.enterContext(
            patch(
                "app.infra.mail.deliver",
                side_effect=lambda cfg, email, purpose, token: self.mail.update(
                    {(email, purpose): token}
                ),
            )
        )

    async def link(self, purpose):
        for _ in range(40):
            if (self.email, purpose) in self.mail:
                break
            if not await send_next(self.rt):
                break
        value = self.mail.pop((self.email, purpose))
        async with self.rt.db() as db:
            self.assertIsNotNone(
                await db.scalar(select(Challenge).where(Challenge.token_digest == digest(value)))
            )
        return {"purpose": purpose, "token": value}

    async def exchange(self, purpose):
        data = await self.link(purpose)
        result = await self.client.post("auth/challenges/exchange", json=data)
        self.assertEqual(result.status_code, 200, result.text)
        self.assertNotIn(data["token"], result.text)
        self.assertEqual(
            (await self.client.post("auth/challenges/exchange", json=data)).status_code, 400
        )
        return result.json()["csrf"]

    async def apply(self):
        data = {
            "full_name": "José",
            "email": self.email,
            "password": self.password,
            "accept_terms": True,
            "read_privacy": True,
            "version": VERSION,
        }
        result = await self.client.post("auth/registration/start", json=data)
        self.assertEqual(result.status_code, 202)

    async def test_verified_registration(self):
        await self.apply()
        self.client.headers["X-CSRF-Token"] = await self.exchange("signup")
        path = "auth/registration/complete"
        data = {"request_id": str(uuid4())}
        self.assertEqual(
            (await self.client.post(path, json={**data, "admin": True})).status_code, 422
        )
        self.assertEqual((await self.client.post(path, json=data)).status_code, 201)
        self.assertEqual((await self.client.get("auth/session")).status_code, 401)
        login = await self.client.post(
            "auth/login", json={"identifier": self.email.upper(), "password": self.password}
        )
        self.assertEqual(login.status_code, 200)
        self.assertEqual(login.json()["display_name"], "José")
        self.assertFalse(login.json()["admin"])
        async with self.rt.db() as db:
            rows = await db.scalars(
                select(Acceptance)
                .join(Email, Acceptance.account_id == Email.account_id)
                .where(Email.comparison_key == self.email)
            )
            self.assertEqual(len(rows.all()), 2)

    async def test_retired_proofs_rejected(self):
        for purpose in ["invite", "register"]:
            old = {"purpose": purpose, "token": "a" * 43}
            self.assertEqual(
                (await self.client.post("auth/challenges/exchange", json=old)).status_code, 422
            )
        self.assertEqual(
            (
                await self.client.post("auth/registration/start", json={"email": self.email})
            ).status_code,
            422,
        )

    async def test_mail_failure_isolated_from_login(self):
        await self.apply()
        with patch("app.infra.mail.deliver", side_effect=OSError("unavailable")):
            for _ in range(40):
                if not await send_next(self.rt):
                    break
        async with self.rt.db() as db:
            job = await db.scalar(select(Outbox).where(Outbox.address == self.email))
            assert job
            self.assertEqual((job.state, job.failure, job.attempts), ("uncertain", "transport", 1))
        await self.login()

    async def test_reset(self):
        await self.login()
        async with self.rt.db.begin() as db:
            db.add(
                Email(
                    account_id=self.account.id,
                    address=self.email,
                    comparison_key=self.email,
                    verified_at=datetime.now(UTC),
                )
            )
        path = "auth/password/forgot"
        first = await self.client.post(path, json={"email": self.email})
        other = await self.client.post(path, json={"email": "none" + self.email})
        self.assertEqual((first.status_code, first.text), (202, other.text))
        await self.client.post(path, json={"email": self.email})
        link = await self.link("reset")
        results = await asyncio.gather(
            *(self.client.post("auth/challenges/exchange", json=link) for _ in range(2))
        )
        self.assertEqual(sorted(r.status_code for r in results), [200, 400])
        self.client.headers["X-CSRF-Token"] = next(
            r.json()["csrf"] for r in results if r.status_code == 200
        )
        data = {"password": self.password + "new", "confirmation": self.password + "new"}
        self.assertEqual(
            (await self.client.post("auth/password/reset", json=data)).status_code, 204
        )
        self.assertEqual(
            (await self.client.post("auth/password/reset", json=data)).status_code, 400
        )
        self.assertEqual((await self.client.get("auth/session")).status_code, 401)
        self.password = data["password"]
        await self.login()

    async def test_expired_and_closed(self):
        await self.apply()
        data = await self.link("signup")
        async with self.rt.db.begin() as db:
            await db.execute(
                update(Challenge)
                .where(Challenge.token_digest == digest(data["token"]))
                .values(expires_at=datetime.now(UTC) - timedelta(seconds=5))
            )
        path = "auth/challenges/exchange"
        self.assertEqual((await self.client.post(path, json=data)).status_code, 400)
        self.rt.cfg.registration_enabled = False
        self.assertEqual((await self.client.post(path, json=data)).status_code, 403)

    async def test_profile_and_sessions(self):
        await self.login()
        data = {"version": 0, "full_name": "João"}
        self.assertEqual(
            (await self.client.patch("me", json={**data, "time_zone": "UTC"})).status_code, 422
        )
        self.assertNotIn("time_zone", (await self.client.get("me")).json())
        self.assertEqual((await self.client.patch("me", json=data)).status_code, 200)
        self.assertEqual((await self.client.patch("me", json=data)).status_code, 409)
        self.assertEqual((await self.client.get("auth/session")).json()["display_name"], "João")
        self.assertEqual((await self.client.delete("me/sessions")).status_code, 403)
        sessions = (await self.client.get("me/sessions")).json()
        self.assertTrue(sessions[0]["current"])
        self.assertNotIn("digest", sessions[0])
        r = await self.client.post(
            "auth/reauthenticate", json={"password": self.password, "purpose": "sessions"}
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual((await self.client.delete("me/sessions")).status_code, 403)
        self.client.headers["X-CSRF-Token"] = r.json()["csrf"]
        self.assertEqual((await self.client.delete("me/sessions")).status_code, 204)
        self.assertEqual((await self.client.get("me")).status_code, 401)

    async def test_change_email_bound_to_destination(self):
        await self.login()
        async with self.rt.db.begin() as db:
            db.add(
                Email(
                    account_id=self.account.id,
                    address=self.email,
                    comparison_key=self.email,
                    verified_at=datetime.now(UTC),
                )
            )
        r = await self.client.post(
            "auth/reauthenticate", json={"password": self.password, "purpose": "email"}
        )
        self.client.headers["X-CSRF-Token"] = r.json()["csrf"]
        path = "me/email/start"
        destination = "new" + self.email
        r = await self.client.post(path, json={"email": destination})
        self.assertEqual(r.json()["next"], "old")
        csrf = await self.exchange("old")
        r = await self.client.post(path, json={"email": "other" + self.email, "proof_csrf": csrf})
        self.assertEqual(r.status_code, 400)
        self.assertEqual((await self.client.get("me")).json()["email"], self.email)
        r = await self.client.post(path, json={"email": destination, "proof_csrf": csrf})
        self.assertEqual(r.json()["next"], "email")
        self.email = destination
        proof = await self.exchange("email")
        r = await self.client.post("me/email/complete", json={"proof_csrf": proof})
        self.assertEqual(r.status_code, 204, r.text)
        self.assertEqual((await self.client.get("auth/session")).status_code, 401)
        await self.login()
        self.assertEqual((await self.client.get("me")).json()["email"], self.email)

    async def test_add_email_and_password(self):
        await self.login()
        r = await self.client.post(
            "auth/reauthenticate", json={"password": self.password, "purpose": "email"}
        )
        self.client.headers["X-CSRF-Token"] = r.json()["csrf"]
        self.assertEqual(
            (await self.client.post("me/email/start", json={"email": self.email})).status_code, 202
        )
        csrf = await self.exchange("email")
        r = await self.client.post("me/email/complete", json={"proof_csrf": csrf})
        self.assertEqual(r.status_code, 204, r.text)
        await self.login()
        self.assertEqual((await self.client.get("me")).json()["email"], self.email)
        r = await self.client.post(
            "me/password",
            json={
                "current": self.password,
                "password": self.password + "2",
                "confirmation": self.password + "2",
            },
        )
        self.assertEqual(r.status_code, 200, r.text)
        self.password += "2"
        await self.login()
