"""GitHub OAuth Apps. No provider email or access token enters an Orion session."""

import base64
import hashlib
from dataclasses import dataclass
from urllib.parse import urlencode

import httpx2 as http
from pydantic import BaseModel, StrictBool, StrictInt

from .oidc import Provider, ProviderProfile


class User(BaseModel):
    id: StrictInt
    name: str | None = None
    login: str
    email: str | None = None


class UserEmail(BaseModel):
    email: str
    primary: StrictBool
    verified: StrictBool


@dataclass(frozen=True, repr=False)
class GithubOAuth:
    provider: Provider
    transport: http.MockTransport | None = None

    def authorization(self, state: str, verifier: str):
        p = self.provider
        challenge = (
            base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
            .decode()
            .rstrip("=")
        )
        return (
            p.issuer
            + "/login/oauth/authorize?"
            + urlencode(
                {
                    "client_id": p.client_id,
                    "redirect_uri": p.callback,
                    "state": state,
                    "code_challenge": challenge,
                    "code_challenge_method": "S256",
                    "scope": "read:user user:email",
                }
            )
        )

    async def resolve(self, code: str, verifier: str):
        if self.transport is not None and not isinstance(self.transport, http.MockTransport):
            raise TypeError("GitHub exige transporte simulado.")
        p = self.provider
        async with http.AsyncClient(
            transport=self.transport, trust_env=False, follow_redirects=False, timeout=8
        ) as client:
            token = await client.post(
                p.issuer + "/login/oauth/access_token",
                data={
                    "client_id": p.client_id,
                    "client_secret": p.secret,
                    "code": code,
                    "redirect_uri": p.callback,
                    "code_verifier": verifier,
                },
                headers={"Accept": "application/json"},
            )
            token.raise_for_status()
            data = token.json()
            if (
                not isinstance(data, dict)
                or not isinstance(data.get("access_token"), str)
                or not data["access_token"]
            ):
                raise ValueError("Autorização ausente.")
            headers = {
                "Authorization": "Bearer " + data["access_token"],
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            }
            result = await client.get("https://api.github.com/user", headers=headers)
            result.raise_for_status()
            user = User.model_validate(result.json())
            if user.id <= 0:
                raise ValueError("Sujeito ausente.")
            emails = await client.get("https://api.github.com/user/emails", headers=headers)
            if emails.status_code == 403:
                return ProviderProfile(subject=str(user.id), name=(user.name or user.login)[:120])
            emails.raise_for_status()
            verified = [
                item
                for item in (UserEmail.model_validate(v) for v in emails.json())
                if item.primary and item.verified
            ]
            email = verified[0].email if verified else None
            name = user.name or user.login
            return ProviderProfile(
                subject=str(user.id),
                name=name[:120],
                email=email,
                email_verified=bool(email),
            )
