import asyncio
import base64
import hashlib
from dataclasses import replace
from datetime import UTC, datetime
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import httpx2 as http
from sqlalchemy import select

from app.api.identities import BIND, state_key
from app.infra.github import GithubOAuth
from app.infra.identity_models import Challenge, ExternalIdentity, Outbox
from app.infra.models import Email
from app.infra.oidc import Provider
from app.services.identity.registration import VERSION
from app.services.mail_delivery import send_next
from tests.test_platform import PlatformFixture


class SocialTests(PlatformFixture):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.rt.cfg.mail_backend = "test"
        self.client.base_url = "https://localhost/api/v1/"
        self.email = self.name + "@example.org"
        self.key = uuid4().int >> 80
        self.challenge = ""
        self.public_email = None
        self.mail = {}
        self.enterContext(
            patch(
                "app.infra.mail.deliver",
                side_effect=lambda cfg, email, purpose, token: self.mail.update(
                    {(email, purpose): token}
                ),
            )
        )

        async def mock(req: http.Request):
            if req.url.path == "/login/oauth/access_token":
                fields = parse_qs(req.content.decode())
                self.assertEqual(
                    fields["redirect_uri"], ["https://localhost/api/v1/auth/oauth/github/callback"]
                )
                verifier = fields["code_verifier"][0]
                challenge = (
                    base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
                    .decode()
                    .rstrip("=")
                )
                if self.challenge != challenge:
                    return http.Response(400)
                return http.Response(200, json={"access_token": "simulated"})
            if req.url.path == "/user":
                return http.Response(
                    200,
                    json={
                        "id": self.key,
                        "login": uuid4().hex,
                        "name": "Teste Social",
                        "email": self.public_email,
                    },
                )
            self.assertEqual(req.url.path, "/user/emails")
            return http.Response(
                200,
                json=[
                    {"email": self.email, "primary": True, "verified": True}
                    if self.public_email
                    else {"email": self.email, "primary": True, "verified": False}
                ],
            )

        self.sim = GithubOAuth(
            Provider(
                "github",
                "https://github.com",
                "test",
                "test-only",
                "https://localhost/api/v1/auth/oauth/github/callback",
            ),
            http.MockTransport(mock),
        )
        self.rt = replace(self.rt, github=self.sim)
        self.app.state.runtime = self.rt
        self.body = {
            "full_name": "Teste Social",
            "email": self.email,
            "version": VERSION,
            "accept_terms": True,
            "read_privacy": True,
        }

    async def start(self, action):
        r = await self.client.post("auth/oauth/github/start", json={"action": action})
        self.assertEqual(r.status_code, 200)
        params = parse_qs(urlsplit(r.json()["url"]).query)
        self.assertNotIn("client_secret", params)
        self.assertEqual(params["scope"], ["read:user user:email"])
        self.assertEqual(params["code_challenge_method"], ["S256"])
        self.challenge = params["code_challenge"][0]
        return "auth/oauth/github/callback?code=fixture&state=" + params["state"][0]

    async def authorize(self, action):
        path = await self.start(action)
        res = await self.client.get(path)
        self.assertEqual(res.status_code, 303)
        self.assertIn(
            {
                "register": "provider-first-access",
                "login": "provider-login",
                "verify_deletion": "deletion-confirm",
                "cancel_deletion": "cancel-confirm",
            }.get(action, "provider-confirm"),
            res.headers["location"],
        )
        if action == "register":
            csrf = res.headers["location"].split(":")[-1]
            self.client.headers["X-CSRF-Token"] = csrf
            profile = await self.client.post("auth/social/first-access", json={})
            self.assertEqual(profile.status_code, 200)
        self.assertIn("provider-error", (await self.client.get(path)).headers["location"])

    async def drain(self):
        for _ in range(50):
            if not await send_next(self.rt):
                break

    async def test_separate_identity(self):
        await self.authorize("register")
        res = await self.client.post("auth/social/registration", json=self.body)
        self.assertEqual(res.status_code, 202)
        await self.drain()
        result = await self.client.post(
            "auth/challenges/exchange",
            json={"purpose": "signup", "token": self.mail[(self.email, "signup")]},
        )
        self.client.headers["X-CSRF-Token"] = result.json()["csrf"]
        self.assertEqual(
            (
                await self.client.post(
                    "auth/registration/complete", json={"request_id": str(uuid4())}
                )
            ).status_code,
            201,
        )
        async with self.rt.db() as db:
            owner = await db.scalar(select(Email.account_id).where(Email.address == self.email))
            self.assertIsNotNone(owner)
            for table in (Challenge, Outbox):
                self.assertEqual(
                    await db.scalar(
                        select(table.account_id).where(
                            table.address == self.email, table.purpose == "signup"
                        )
                    ),
                    owner,
                )
        self.assertEqual(
            (
                await self.client.post(
                    "auth/login", json={"identifier": self.email, "password": self.password}
                )
            ).status_code,
            401,
        )
        self.assertEqual(
            (
                await self.client.post("auth/password/forgot", json={"email": self.email})
            ).status_code,
            202,
        )
        await self.drain()
        self.assertNotIn((self.email, "reset"), self.mail)
        self.public_email = "unverified@example.org"
        await self.authorize("login")
        login = await self.client.post("auth/oidc/complete", json={})
        self.assertEqual(login.status_code, 200)
        self.client.headers["X-CSRF-Token"] = login.json()["csrf"]
        self.assertEqual(login.json()["method"], "github")
        self.assertFalse(login.json()["has_password"])
        self.assertNotIn("simulated", login.text)
        await self.authorize("reauthenticate")
        auth = await self.client.post("auth/oidc/complete", json={})
        self.assertNotEqual(login.json()["csrf"], auth.json()["csrf"])
        self.client.headers["X-CSRF-Token"] = auth.json()["csrf"]
        item = (await self.client.get("me/identities")).json()[0]
        self.assertEqual((await self.client.delete("me/identities/" + item["id"])).status_code, 409)

        await self.authorize("verify_deletion")
        confirmed = await self.client.post("auth/oidc/complete", json={})
        self.client.headers["X-CSRF-Token"] = confirmed.json()["csrf"]
        self.assertEqual(
            (await self.client.post("me/deletion", json={"confirmation": "EXCLUIR"})).status_code,
            202,
        )
        await self.authorize("cancel_deletion")
        self.assertEqual(
            (await self.client.post("auth/social/cancel-deletion", json={})).status_code, 204
        )
        self.assertEqual(
            (await self.client.post("auth/social/cancel-deletion", json={})).status_code, 403
        )
        await self.authorize("login")
        self.assertEqual((await self.client.post("auth/oidc/complete", json={})).status_code, 200)

    async def test_verified_provider_creates_account_and_session_without_second_email_challenge(self):
        self.public_email = "public-profile-present"
        await self.authorize("register")
        result = await self.client.post("auth/social/registration", json=self.body)
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(result.json()["session"]["method"], "github")
        self.assertFalse(result.json()["session"]["has_password"])
        async with self.rt.db() as db:
            owner = await db.scalar(select(Email.account_id).where(Email.comparison_key == self.email))
            self.assertIsNotNone(owner)
            ext = await db.scalar(
                select(ExternalIdentity).where(
                    ExternalIdentity.account_id == owner,
                    ExternalIdentity.provider == "github",
                )
            )
            self.assertIsNotNone(ext)
            email = await db.get(Email, owner)
            self.assertIsNotNone(email.verified_at)
        self.assertNotIn((self.email, "signup"), self.mail)

    async def test_verified_social_email_never_merges_existing_account_automatically(self):
        self.public_email = "public-profile-present"
        async with self.rt.db.begin() as db:
            db.add(
                Email(
                    account_id=self.account.id,
                    address=self.email,
                    comparison_key=self.email,
                    verified_at=datetime.now(UTC),
                )
            )
        await self.authorize("login")
        first = await self.client.post("auth/oidc/complete", json={})
        self.assertEqual(first.status_code, 200)
        self.client.headers["X-CSRF-Token"] = first.json()["csrf"]
        self.assertEqual(
            (await self.client.post("auth/social/first-access", json={})).status_code, 200
        )
        result = await self.client.post("auth/social/registration", json=self.body)
        self.assertEqual(result.status_code, 409)
        async with self.rt.db() as db:
            self.assertIsNone(
                await db.scalar(
                    select(ExternalIdentity).where(ExternalIdentity.account_id == self.account.id)
                )
            )

    async def test_no_merge(self):
        async with self.rt.db.begin() as db:
            db.add(
                Email(
                    account_id=self.account.id,
                    address=self.email,
                    comparison_key=self.email,
                    verified_at=datetime.now(UTC),
                )
            )
        await self.authorize("register")
        self.assertEqual(
            (await self.client.post("auth/social/registration", json=self.body)).status_code, 202
        )
        await self.drain()
        self.assertNotIn((self.email, "signup"), self.mail)
        async with self.rt.db() as db:
            self.assertIsNone(
                await db.scalar(
                    select(ExternalIdentity).where(ExternalIdentity.account_id == self.account.id)
                )
            )

    async def test_expired_state_and_no_redirect_override(self):
        invalid = await self.client.post(
            "auth/oauth/github/start",
            json={"action": "login", "redirect_uri": "https://example.invalid"},
        )
        self.assertEqual(invalid.status_code, 422)
        path = await self.start("login")
        key = state_key("github", self.client.cookies[BIND], path.split("&state=")[1])
        self.assertTrue(0 < await self.rt.redis.ttl(key) <= 300)
        await self.rt.redis.pexpire(key, 1)
        await asyncio.sleep(0.02)
        self.assertEqual((await self.client.get(path)).headers["location"], "/login#provider-error")
        self.assertEqual((await self.client.post("auth/oidc/complete", json={})).status_code, 403)

    async def test_wrong_state_and_verifier(self):
        path = await self.start("login")
        self.assertIn("provider-error", (await self.client.get(path + "other")).headers["location"])
        self.challenge = "invalid"
        self.assertIn("provider-error", (await self.client.get(path)).headers["location"])
        self.assertEqual((await self.client.post("auth/oidc/complete", json={})).status_code, 403)
        self.assertEqual(
            (
                await self.client.post("auth/oidc/github/start", json={"action": "login"})
            ).status_code,
            404,
        )
