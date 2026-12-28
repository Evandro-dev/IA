import hmac
import json
import secrets
import time
import unittest
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import httpx2 as http
from pydantic import ValidationError
from sqlalchemy import select, update

from app.core.config import Settings
from app.infra.identity_models import Attempt, Outbox
from app.infra.mail_simulation import Simulation
from app.services.mail_delivery import send_next, sweep_mail
from app.services.mail_dispatch import circuit
from app.services.mail_events import metrics, receive_simulated
from app.services.mail_service import MailService
from app.services.mail_templates import LINKS, NOTICES, render
from tests.test_platform import PlatformFixture


class TemplateTests(unittest.TestCase):
    def test_versions(self):
        for purpose in LINKS.keys() | NOTICES.keys():
            msg = render("http://localhost", purpose, "sample" if purpose in LINKS else None)
            self.assertIn(msg.subject.split(" · ")[1], msg.html)
            self.assertIn(msg.subject.split(" · ")[1], msg.text)
            self.assertNotIn("<script", msg.html)
            self.assertNotIn("<img", msg.html)
            self.assertEqual("/verify#" in msg.text, purpose in LINKS)
        with self.assertRaises(ValueError):
            render("javascript:bad", "signup", "test")

    def test_reject_production(self):
        for host in ("mailpit", "MAILPIT.", "127.0.0.1"):
            with self.assertRaisesRegex(ValidationError, "Mailpit"):
                Settings(
                    work_mode="production",
                    mail_backend="smtp",
                    smtp_host=host,
                    smtp_from="demo@example.org",
                    smtp_starttls=True,
                )


class MailTests(PlatformFixture):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.rt.cfg.mail_backend = "test"
        await self.rt.redis.delete(circuit("brevo"))
        self.email = self.name + "@example.org"
        self.key = uuid4()

    async def prepare(self):
        async with self.rt.db.begin() as db:
            for _ in range(2):
                self.assertEqual(
                    await MailService.enqueue(
                        db, self.email, "welcome", self.account, intent=self.key
                    ),
                    self.key,
                )
            await db.execute(
                update(Outbox)
                .where(Outbox.id == self.key)
                .values(available_at=datetime.now(UTC) - timedelta(days=365))
            )

    async def job(self):
        async with self.rt.db() as db:
            job = await db.get(Outbox, self.key)
            assert job
            return job

    async def test_resend_rate_and_replay(self):
        await self.prepare()
        seen = []

        async def mock(req: http.Request):
            seen.append((req.headers["Idempotency-Key"], req.content))
            if len(seen) == 1:
                return http.Response(429, headers={"Retry-After": "45"})
            return http.Response(200, json={"id": self.name})

        sim = Simulation("resend", http.MockTransport(mock))
        self.assertTrue(await send_next(self.rt, sim))
        job = await self.job()
        self.assertEqual(job.state, "retry_scheduled")
        self.assertGreater((job.available_at - datetime.now(UTC)).total_seconds(), 40)
        async with self.rt.db.begin() as db:
            await db.execute(
                update(Outbox)
                .where(Outbox.id == self.key)
                .values(available_at=datetime.now(UTC) - timedelta(days=365))
            )
        await send_next(self.rt, sim)
        self.assertEqual(seen[0], seen[1])
        self.assertEqual((await self.job()).state, "accepted")
        async with self.rt.db() as db:
            self.assertEqual(
                len((await db.scalars(select(Attempt).where(Attempt.outbox_id == self.key))).all()),
                2,
            )
        stamp = int(time.time())
        secret = secrets.token_bytes(32)

        async def receive(state, when, valid=True):
            raw = json.dumps(
                {
                    "provider": "resend",
                    "intent": str(self.key),
                    "message_id": self.name,
                    "event_id": state + self.name,
                    "state": state,
                }
            ).encode()
            signature = hmac.digest(secret, str(when).encode() + b"." + raw, "sha256")
            return await receive_simulated(
                self.rt, raw, when, signature if valid else b"bad", secret
            )

        self.assertFalse(await receive("delivered", stamp - 500))
        self.assertFalse(await receive("delivered", stamp, False))
        self.assertTrue(await receive("delivered", stamp))
        self.assertFalse(await receive("delivered", stamp))
        self.assertTrue(await receive("deferred", stamp))
        self.assertEqual((await self.job()).state, "delivered")
        self.assertTrue(await receive("complaint", stamp))
        self.assertIn("complaint", (await metrics(self.rt))["alerts"])

    async def test_timeout_and_reconciliation(self):
        await self.prepare()

        async def mock(req: http.Request):
            self.assertNotIn("Idempotency-Key", req.headers)
            self.assertIn("htmlContent", json.loads(req.content))
            raise http.ReadTimeout("fixture")

        sim = Simulation("brevo", http.MockTransport(mock))
        await send_next(self.rt, sim)
        self.assertEqual((await self.job()).state, "uncertain")
        secret = secrets.token_bytes(32)
        raw = json.dumps(
            {
                "provider": "brevo",
                "event_id": self.name,
                "intent": str(self.key),
                "message_id": self.name,
                "state": "bounced",
            }
        ).encode()
        stamp = int(time.time())
        self.assertTrue(
            await receive_simulated(
                self.rt,
                raw,
                stamp,
                hmac.digest(secret, str(stamp).encode() + b"." + raw, "sha256"),
                secret,
            )
        )
        self.assertEqual((await self.job()).state, "bounced")

    async def test_block_and_isolation(self):
        await self.prepare()

        async def mock(req: http.Request):
            return http.Response(401)

        sim = Simulation("brevo", http.MockTransport(mock))
        self.rt.cfg.mail_backend = "smtp"
        with self.assertRaises(ValueError):
            await send_next(self.rt, sim)
        self.rt.cfg.mail_backend = "test"

        async def clear_circuit():
            await self.rt.redis.delete(circuit("brevo"))

        self.addAsyncCleanup(clear_circuit)
        await send_next(self.rt, sim)
        self.assertFalse(await send_next(self.rt, sim))
        self.assertIn("brevo", (await metrics(self.rt))["circuits"])
        self.assertEqual((await self.job()).state, "failed_permanent")

    async def test_claim_sweep(self):
        await self.prepare()
        async with self.rt.db.begin() as db:
            await db.execute(
                update(Outbox)
                .where(Outbox.id == self.key)
                .values(state="sending", claimed_at=datetime.now(UTC) - timedelta(minutes=4))
            )
        await sweep_mail(self.rt)
        self.assertEqual((await self.job()).state, "uncertain")
