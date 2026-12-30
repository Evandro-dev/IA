import time
import unittest
from functools import partial
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import httpx2
from authlib.common.errors import AuthlibBaseError, OAuthError
from authlib.integrations.httpx_client import AsyncOAuth2Client
from joserfc import jwt
from joserfc.errors import InvalidClaimError, JoseError
from joserfc.jwk import RSAKey
from pydantic import SecretStr

from app.core.config import PERSONAL_TENANT, Settings
from app.infra.oidc import ISSUED_AT_SKEW_SECONDS, Provider, ProviderProfile, configured, subject
from app.services.identity.oauth import rejection_reason
from app.services.identity.registration import VERSION
from tests.test_platform import PlatformFixture


class OidcClaims(unittest.TestCase):
    def test_callback_reasons_never_include_provider_input(self):
        for error, reason in [
            (InvalidClaimError("iat", "private"), "claim_iat"),
            (InvalidClaimError("private"), "id_token"),
            (OAuthError("invalid_client", "private"), "invalid_client"),
            (OAuthError("private", "private"), "provider_response"),
            (OSError("private"), "provider_http"),
        ]:
            self.assertEqual(rejection_reason(error), reason)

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
        self.assertFalse(profile.email_verified)
        self.assertTrue(check(email="fixture@gmail.com", email_verified=True).email_verified)
        self.assertTrue(
            check(email="a@example.org", email_verified=True, hd="example.org").email_verified
        )
        now = int(time.time())
        with patch("app.infra.oidc.time", return_value=now):
            for delta in (1, ISSUED_AT_SKEW_SECONDS):
                self.assertEqual(check(iat=now + delta).subject, "abc")
            for bad_time in (
                {"iat": now + ISSUED_AT_SKEW_SECONDS + 1},
                {"iat": now - 60, "exp": now},
                {"iat": now - 60, "exp": now - 1},
                {"nbf": now + 1},
                {"iat": now + 1, "nonce": "invalid"},
                {"iat": now + 1, "aud": "other"},
            ):
                with self.subTest(claim=bad_time), self.assertRaises((JoseError, AuthlibBaseError)):
                    check(**bad_time)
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
    async def test_google_login_with_signed_token_one_second_ahead(self):
        self.rt.cfg.mail_backend = "test"
        self.client.base_url = "https://localhost/api/v1/"
        provider = Provider(
            "google",
            "https://accounts.google.com",
            "test",
            "fixture",
            "https://localhost/api/v1/auth/oidc/google/callback",
        )
        key = RSAKey.generate_key(2048, parameters={"kid": "fixture"})
        now = int(time.time())
        discovery = {
            "issuer": provider.issuer,
            "authorization_endpoint": provider.issuer + "/o/oauth2/v2/auth",
            "token_endpoint": "https://oauth2.googleapis.com/token",
            "jwks_uri": "https://www.googleapis.com/oauth2/v3/certs",
        }

        async def respond(request: httpx2.Request):
            url = str(request.url)
            if url == provider.issuer + "/.well-known/openid-configuration":
                return httpx2.Response(200, json=discovery)
            if url == discovery["jwks_uri"]:
                return httpx2.Response(200, json={"keys": [key.as_dict(private=False)]})
            self.assertEqual(url, discovery["token_endpoint"])
            fields = parse_qs(request.content.decode())
            self.assertEqual(fields["code"], ["fixture"])
            self.assertEqual(fields["redirect_uri"], [provider.callback])
            self.assertIn("code_verifier", fields)
            signed = jwt.encode(
                {"alg": "RS256", "kid": "fixture"},
                {
                    "sub": uuid4().hex,
                    "iss": provider.issuer,
                    "aud": provider.client_id,
                    "iat": now + 1,
                    "exp": now + 3600,
                    "nonce": query["nonce"][0],
                    "name": "Teste Social",
                },
                key,
            )
            return httpx2.Response(
                200,
                json={
                    "id_token": signed,
                    "access_token": "fixture",
                    "token_type": "Bearer",
                    "expires_in": 3600,
                },
            )

        transport = httpx2.MockTransport(respond)
        http = partial(httpx2.AsyncClient, transport=transport)
        oauth = partial(AsyncOAuth2Client, transport=transport)
        with (
            patch("app.infra.oidc.configured", return_value={"google": provider}),
            patch("app.infra.oidc.httpx2.AsyncClient", http),
            patch("app.infra.oidc.AsyncOAuth2Client", oauth),
            patch("app.infra.oidc.time", return_value=now),
        ):
            start = await self.client.post(
                "auth/oidc/google/start", json={"action": "login", "accepted_version": VERSION}
            )
            query = parse_qs(urlsplit(start.json()["url"]).query)
            callback = await self.client.get(
                "auth/oidc/google/callback",
                params={"code": "fixture", "iss": provider.issuer, "state": query["state"][0]},
            )
            self.assertEqual(callback.headers["location"], "/login?oauth=return#provider-login")
            login = await self.client.post("auth/oidc/complete", json={"mode": "access"})
            self.assertEqual(login.status_code, 200)
            self.assertFalse(login.json()["has_password"])
            self.assertEqual((await self.client.get("auth/session")).json()["method"], "google")

    async def test_callback_failure_is_safe_and_consumed(self):
        self.client.base_url = "https://localhost/api/v1/"
        p = Provider(
            "google", "https://accounts.google.com", "test", "fixture", "https://localhost/callback"
        )
        with (
            patch("app.infra.oidc.configured", return_value={"google": p}),
            patch(
                "app.infra.oidc.metadata",
                return_value={"authorization_endpoint": "https://accounts.google.com/example"},
            ),
            patch(
                "app.infra.oidc.resolve", side_effect=OAuthError("invalid_grant", "private")
            ) as resolve,
        ):
            start = await self.client.post("auth/oidc/google/start", json={"action": "login"})
            state = parse_qs(urlsplit(start.json()["url"]).query)["state"][0]
            path = "auth/oidc/google/callback?code=private&state=" + state
            with self.assertLogs("uvicorn.error", level="WARNING") as captured:
                for _ in range(2):
                    response = await self.client.get(path)
                    self.assertEqual(
                        response.headers["location"], "/login?oauth=return#provider-error"
                    )
            resolve.assert_awaited_once()
            self.assertIn("reason=invalid_grant", captured.output[0])
            self.assertIn("reason=invalid_state", captured.output[1])
            self.assertNotIn("private", str(captured.output))
            self.assertNotIn(state, str(captured.output))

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
        self.enterContext(
            patch("app.infra.oidc.resolve", return_value=ProviderProfile(subject=uuid4().hex))
        )

        async def external(action):
            res = await self.client.post("auth/oidc/google/start", json={"action": action})
            self.assertEqual(res.status_code, 200, res.text)
            params = parse_qs(urlsplit(res.json()["url"]).query)
            self.assertEqual(params["scope"], ["openid profile email"])
            self.assertEqual(params["code_challenge_method"], ["S256"])
            self.assertIn("nonce", params)
            path = "auth/oidc/google/callback?code=stub&state=" + params["state"][0]
            result = await self.client.get(path)
            self.assertEqual(
                result.headers["location"],
                "/login?oauth=return#provider-login"
                if action == "login"
                else "/login?oauth=return#provider-confirm",
            )
            self.assertIn("provider-error", (await self.client.get(path)).headers["location"])
            return await self.client.post(
                "auth/oidc/complete", json={"mode": "access" if action == "login" else "confirm"}
            )

        first = await external("login")
        self.assertEqual(first.status_code, 403)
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

    async def test_automatic_google_and_microsoft(self):
        self.rt.cfg.mail_backend = "test"
        self.client.base_url = "https://localhost/api/v1/"
        for name, issuer, verified in (
            ("google", "https://accounts.google.com", True),
            ("microsoft", f"https://login.microsoftonline.com/{PERSONAL_TENANT}/v2.0", False),
        ):
            with self.subTest(provider=name):
                p = Provider(name, issuer, "fixture", "test", "https://localhost/callback")
                email = uuid4().hex + "@gmail.com"
                sub = uuid4().hex
                profile = ProviderProfile(
                    subject=sub, name="Nome de Teste", email=email, email_verified=verified
                )
                with (
                    patch("app.infra.oidc.configured", return_value={name: p}),
                    patch(
                        "app.infra.oidc.metadata",
                        return_value={"authorization_endpoint": issuer + "/example"},
                    ),
                    patch("app.infra.oidc.resolve", return_value=profile) as resolve,
                ):

                    async def complete(action, version, name=name):
                        prefix = f"auth/oidc/{name}"
                        start = await self.client.post(
                            prefix + "/start", json={"action": action, "accepted_version": version}
                        )
                        self.assertEqual(start.status_code, 200)
                        state = parse_qs(urlsplit(start.json()["url"]).query)["state"][0]
                        response = await self.client.get(
                            prefix + "/callback?state=" + state + "&code=testing"
                        )
                        self.assertEqual(
                            response.headers["location"], "/login?oauth=return#provider-login"
                        )
                        return await self.client.post("auth/oidc/complete", json={"mode": "access"})

                    self.assertEqual((await complete("login", "obsolete")).status_code, 403)
                    result = await complete("login", VERSION)
                    self.assertEqual(result.status_code, 200)
                    view = result.json()
                    self.assertFalse(view["admin"])
                    self.assertFalse(view["has_password"])
                    self.assertEqual(view["method"], name)
                    self.assertEqual(view["display_name"], "Nome de Teste")
                    self.assertLessEqual(len(view["username"]), 20)
                    self.assertNotIn(sub, result.text)
                    self.assertEqual(
                        (await self.client.get("me")).json()["email"], email if verified else None
                    )
                    self.client.headers["X-CSRF-Token"] = view["csrf"]
                    self.assertEqual((await self.client.delete("auth/session")).status_code, 204)
                    resolve.return_value = ProviderProfile(subject=sub, name="Outro nome")
                    result = await complete("register", VERSION)
                    self.assertEqual(result.json()["id"], view["id"])
                    self.assertEqual(result.json()["display_name"], view["display_name"])
                    self.client.headers["X-CSRF-Token"] = result.json()["csrf"]
                    self.assertEqual((await self.client.delete("auth/session")).status_code, 204)
