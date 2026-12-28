from typing import Literal

from pydantic import Field, SecretStr

from app.schemas.identity.base import Strict


class Destination(Strict):
    email: str = Field(max_length=254)


class RecoveryRequest(Destination):
    alternate: bool = False


class Proof(Strict):
    purpose: Literal["reset", "email", "old", "signup", "recovery"]
    token: SecretStr = Field(min_length=40, max_length=64)
