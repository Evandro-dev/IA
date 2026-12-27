"""GitHub OAuth Apps contract. Only explicitly injected offline transports are accepted."""

import base64
import hashlib
from dataclasses import dataclass
from urllib.parse import urlencode

import httpx2 as http
from pydantic import BaseModel, StrictInt

from .oidc import Provider


class User(BaseModel):
    id: StrictInt


@dataclass(frozen=True, repr=False)
class GithubSimulator:
    transport: http.MockTransport
    origin: str

    @property
    def provider(self):
        return Provider(
            "github",
            "https://github.com",
            "test-only",
            "test-only",
            self.origin + "/api/v1/auth/oauth/github/callback",
        )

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
                }
            )
        )

    async def resolve(self, code: str, verifier: str):
        if not isinstance(self.transport, http.MockTransport):
            raise TypeError("GitHub exige transporte simulado.")
        p = self.provider
        async with http.AsyncClient(
            transport=self.transport, trust_env=False, follow_redirects=False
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
            result = await client.get(
                "https://api.github.com/user",
                headers={"Authorization": "Bearer " + data["access_token"]},
            )
            result.raise_for_status()
            user = User.model_validate(result.json())
            if user.id <= 0:
                raise ValueError("Sujeito ausente.")
            # A verified Orion email is collected independently; no user:email scope needed.
            return str(user.id)
