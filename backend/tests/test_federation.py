import time
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

from authlib.common.errors import AuthlibBaseError
from joserfc import jwt
from joserfc.errors import JoseError
from joserfc.jwk import RSAKey
from pydantic import SecretStr

from app.config import PERSONAL_TENANT, Settings
from app.infra.oidc import Provider, ProviderProfile, configured, subject
from tests.test_platform import PlatformFixture


class OidcClaims(unittest.TestCase):
    def test_provider_isolation_and_callback_origins(self):
        origin = "https://localhost:8443"
        app = Settings(
            work_mode="development",
            public_origin=origin,
            origins=[origin],
            google_client_id="sample",
            google_client_secret=SecretStr("sample-secret"),
            github_client_id="sample",
            github_client_secret=SecretStr("sample-secret"),
            microsoft_client_id="sample",
            microsoft_client_secret=SecretStr("sample-secret"),
            microsoft_tenant=str(uuid4()),
        )
        enabled = configured(app)
        self.assertEqual(set(enabled), {"google", "github", "microsoft"})
        for key, item in enabled.items():
            route = "oauth" if key == "github" else "oidc"
            self.assertEqual(item.callback, f"{origin}/api/v1/auth/{route}/{key}/callback")
            self.assertNotIn("sample-secret", repr(item))
        self.assertEqual(configured(app.model_copy(update={"work_mode": "test"})), {})
        with self.assertRaises(ValueError):
            Settings(public_origin=origin, origins=[origin], google_client_id="sample")
        with self.assertRaises(ValueError):
            Settings(
                public_origin="http://localhost",
                origins=["http://localhost"],
                github_client_id="sample",
                github_client_secret=SecretStr("sample-secret"),
            )

    def test_personal_microsoft_account(self):
        origin = "https://localhost:8443"
        self.assertEqual(Settings.model_fields["microsoft_tenant"].default, PERSONAL_TENANT)
        for tenant in (PERSONAL_TENANT, "consumers"):
            settings = Settings(
                work_mode="development",
                public_origin=origin,
                origins=[origin],
                microsoft_client_id="sample",
                microsoft_client_secret=SecretStr("sample-secret"),
                microsoft_tenant=tenant,
            )
            provider = configured(settings)["microsoft"]
            self.assertEqual(
                provider.issuer, f"https://login.microsoftonline.com/{PERSONAL_TENANT}/v2.0"
            )
            self.assertEqual(provider.callback, origin + "/api/v1/auth/oidc/microsoft/callback")

    def test_signed_id_token(self):
        p = Provider(
            "google", "https://accounts.google.com", "test", "fixture", "https://localhost/callback"
        )
        key = RSAKey.generate_key(2048, parameters={"kid": "test"})
        keys = {"keys": [key.as_dict(private=False)]}

        def check(**changes):
            claims = {
                "iss": p.issuer,
                "aud": p.client_id,
                "sub": "abc",
                "iat": int(time.time()),
                "exp": int(time.time()) + 120,
                "nonce": "nonce",
                **changes,
            }
            token = jwt.encode({"alg": "RS256", "kid": "test"}, claims, key)
            return subject(p, "nonce", {"id_token": token}, keys)

        profile = check(name="Nome de Teste", email="teste@example.org", email_verified=True)
        self.assertEqual(profile.subject, "abc")
        self.assertEqual(profile.name, "Nome de Teste")
        self.assertEqual(profile.email, "teste@example.org")
        self.assertTrue(profile.email_verified)
        for bad in [
            {"iss": "https://other.invalid"},
            {"aud": "other"},
            {"exp": 1},
            {"nonce": "invalid"},
            {"azp": "other"},
        ]:
            with (
                self.subTest(claim=bad),
                self.assertRaises((ValueError, JoseError, AuthlibBaseError)),
            ):
                check(**bad)
        tenant = str(uuid4())
        original = p
        p = Provider(
            "microsoft",
            "https://login.microsoftonline.com/" + tenant + "/v2.0",
            "test",
            "fixture",
            "https://localhost/callback",
        )
        self.assertEqual(check(tid=tenant).subject, "abc")
        with self.assertRaises(ValueError):
            check(tid=str(uuid4()))
        p = original
        keys["keys"] = [
            RSAKey.generate_key(2048, parameters={"kid": "test"}).as_dict(private=False)
        ]
        with self.assertRaises(JoseError):
            check()


class Federation(PlatformFixture):
    async def test_setup_only_on_local_development(self):
        for mode, origin, available in [
            ("test", "http://localhost:8000", False),
            ("production", "https://localhost:8443", False),
            ("development", "https://unrelated.invalid", False),
            ("development", "https://localhost:8443", True),
            ("development", "http://127.0.0.1:8000", True),
        ]:
            with (
                patch.object(self.rt.cfg, "work_mode", mode),
                patch.object(self.rt.cfg, "public_origin", origin),
            ):
                opts = (await self.client.get("auth/options")).json()
                self.assertIs(opts["provider_setup"], available)
                self.assertEqual(opts["providers"], [])
                self.assertNotIn("client_secret", str(opts))

    async def test_unconfigured(self):
        self.assertEqual((await self.client.get("auth/options")).json()["providers"], [])
        self.assertEqual(
            (
                await self.client.post("auth/oidc/google/start", json={"action": "login"})
            ).status_code,
            404,
        )

    async def test_explicit_link_login_and_unlink(self):
        self.client.base_url = "https://localhost/api/v1/"
        p = Provider(
            "google", "https://accounts.google.com", "test", "fixture", "https://localhost/callback"
        )
        self.enterContext(patch("app.infra.oidc.configured", return_value={"google": p}))
        self.enterContext(
            patch(
                "app.infra.oidc.metadata",
                return_value={"authorization_endpoint": "https://accounts.google.com/example"},
            )
        )
        self.enterContext(patch("app.infra.oidc.resolve", return_value=ProviderProfile(subject=uuid4().hex)))

        async def external(action):
            res = await self.client.post("auth/oidc/google/start", json={"action": action})
            self.assertEqual(res.status_code, 200, res.text)
            params = parse_qs(urlsplit(res.json()["url"]).query)
            self.assertEqual(params["scope"], ["openid profile email"])
            self.assertEqual(params["code_challenge_method"], ["S256"])
            self.assertIn("nonce", params)
            path = "auth/oidc/google/callback?code=stub&state=" + params["state"][0]
            result = await self.client.get(path)
            self.assertEqual(result.headers["location"], "/login#provider-login" if action == "login" else "/login#provider-confirm")
            self.assertIn("provider-error", (await self.client.get(path)).headers["location"])
            return await self.client.post("auth/oidc/complete", json={})

        first = await external("login")
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.json()["next"], "first_access")
        await self.login()

        async def recent():
            s = await self.client.post(
                "auth/reauthenticate", json={"password": self.password, "purpose": "identity"}
            )
            self.client.headers["X-CSRF-Token"] = s.json()["csrf"]

        await recent()
        self.assertEqual((await external("link")).status_code, 200)
        links = (await self.client.get("me/identities")).json()
        self.assertNotIn("subject", links[0])
        blocked = await self.client.post("auth/oidc/google/start", json={"action": "login"})
        self.assertEqual(blocked.status_code, 403)
        stale = self.client.cookies["ia_session"]
        await self.client.delete("auth/session")
        self.client.cookies.set("ia_session", stale, domain="localhost.local")
        res = await external("login")
        self.assertEqual(res.json()["id"], str(self.account.id))
        await self.login()
        await recent()
        self.assertEqual(
            (await self.client.delete("me/identities/" + links[0]["id"])).status_code, 204
        )
