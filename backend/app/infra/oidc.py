"""OpenID Connect adapters. Endpoints and issuers never come from the browser."""

import logging
from dataclasses import dataclass, field
from time import time
from urllib.parse import urlsplit
from uuid import UUID

import httpx2
from authlib.integrations.httpx_client import AsyncOAuth2Client
from authlib.oidc.core import CodeIDToken
from joserfc import jwt
from joserfc.jwk import KeySet

from app.core.config import Settings

log = logging.getLogger("uvicorn.error")
ISSUED_AT_SKEW_SECONDS = 3


@dataclass(frozen=True)
class ProviderProfile:
    subject: str
    name: str | None = None
    email: str | None = None
    email_verified: bool = False


@dataclass(frozen=True)
class Provider:
    name: str
    issuer: str
    client_id: str
    secret: str = field(repr=False)
    callback: str


def configured(cfg: Settings):
    result: dict[str, Provider] = {}
    if cfg.work_mode == "test":
        return result
    for name, client, secret in (
        ("google", cfg.google_client_id, cfg.google_client_secret),
        ("microsoft", cfg.microsoft_client_id, cfg.microsoft_client_secret),
    ):
        if not client or not secret or not secret.get_secret_value().strip():
            continue
        issuer = "https://accounts.google.com"
        if name == "microsoft":
            try:
                tenant = UUID(cfg.microsoft_tenant)
            except ValueError:
                continue
            issuer = f"https://login.microsoftonline.com/{tenant}/v2.0"
        result[name] = Provider(
            name,
            issuer,
            client,
            secret.get_secret_value(),
            cfg.public_origin + "/api/v1/auth/oidc/" + name + "/callback",
        )
    if cfg.github_client_id and cfg.github_client_secret and cfg.work_mode != "test":
        result["github"] = Provider(
            "github",
            "https://github.com",
            cfg.github_client_id,
            cfg.github_client_secret.get_secret_value(),
            cfg.public_origin + "/api/v1/auth/oauth/github/callback",
        )
    return result


async def metadata(p: Provider):
    async with httpx2.AsyncClient(timeout=6, trust_env=False) as client:
        res = await client.get(p.issuer + "/.well-known/openid-configuration")
        res.raise_for_status()
        doc = res.json()
    if doc["issuer"] != p.issuer:
        raise ValueError("issuer")
    hosts = (
        {"accounts.google.com", "oauth2.googleapis.com", "www.googleapis.com"}
        if p.name == "google"
        else {"login.microsoftonline.com"}
    )
    for key in ("authorization_endpoint", "token_endpoint", "jwks_uri"):
        url = urlsplit(doc[key])
        if url.scheme != "https" or url.netloc not in hosts:
            raise ValueError("discovery")
    return doc


def oauth(p: Provider):
    return AsyncOAuth2Client(
        client_id=p.client_id,
        client_secret=p.secret,
        scope="openid profile email",
        redirect_uri=p.callback,
        token_endpoint_auth_method="client_secret_post",
        code_challenge_method="S256",
        timeout=8,
        trust_env=False,
    )


async def authorization(p: Provider, state: str, verifier: str, nonce: str, fresh: bool = False):
    doc = await metadata(p)
    async with oauth(p) as client:
        return client.create_authorization_url(
            doc["authorization_endpoint"],
            state=state,
            code_verifier=verifier,
            nonce=nonce,
            prompt="login" if fresh and p.name == "microsoft" else "select_account",
            **({"max_age": "0"} if fresh else {}),
        )[0]


def subject(p: Provider, nonce: str, tokens, keys) -> ProviderProfile:
    data = jwt.decode(tokens["id_token"], KeySet.import_key_set(keys), algorithms=["RS256"])
    claims = CodeIDToken(
        data.claims,
        data.header,
        params={
            "client_id": p.client_id,
            "nonce": nonce,
            "access_token": tokens.get("access_token"),
        },
    )
    now = int(time())
    # Authlib applies leeway to all time claims. Keep expiry and not-before strict.
    claims.validate(now=now, leeway=ISSUED_AT_SKEW_SECONDS)
    validity = jwt.JWTClaimsRegistry(now=now)
    validity.validate_exp(claims["exp"])
    if "nbf" in claims:
        validity.validate_nbf(claims["nbf"])
    sub = claims["sub"]
    if claims["iss"] != p.issuer or not isinstance(sub, str) or not 1 <= len(sub) <= 255:
        raise ValueError("identity")
    if p.name == "microsoft" and claims.get("tid") != p.issuer.split("/")[3]:
        raise ValueError("tenant")
    if claims["iat"] > now:
        log.info("oidc issued_at_clock_skew provider=%s", p.name)
    name = claims.get("name")
    email = claims.get("email")
    # Third-party Google addresses and Microsoft aliases are not mailbox proofs.
    hd = claims.get("hd")
    verified = (
        p.name == "google"
        and claims.get("email_verified") is True
        and isinstance(email, str)
        and (email.lower().endswith("@gmail.com") or (isinstance(hd, str) and bool(hd.strip())))
    )
    if not isinstance(name, str) or not name.strip():
        name = None
    if not isinstance(email, str) or "@" not in email or len(email) > 254:
        email = None
        verified = False
    return ProviderProfile(
        subject=sub,
        name=name.strip()[:120] if name else None,
        email=email.strip()[:254] if email else None,
        email_verified=verified,
    )


async def resolve(p: Provider, code: str, verifier: str, nonce: str) -> ProviderProfile:
    doc = await metadata(p)
    async with oauth(p) as client:
        tokens = await client.fetch_token(
            doc["token_endpoint"],
            code=code,
            code_verifier=verifier,
            grant_type="authorization_code",
        )
    async with httpx2.AsyncClient(timeout=6, trust_env=False) as http:
        result = await http.get(doc["jwks_uri"])
        result.raise_for_status()
        return subject(p, nonce, tokens, result.json())
