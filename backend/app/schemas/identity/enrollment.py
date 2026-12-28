from uuid import UUID

from pydantic import Field, SecretStr, StrictBool

from app.schemas.identity.base import Strict


class Application(Strict):
    full_name: str = Field(min_length=1, max_length=120)
    email: str = Field(max_length=254)
    accept_terms: StrictBool
    read_privacy: StrictBool
    version: str = Field(max_length=128)
    password: SecretStr = Field(min_length=1, max_length=256)


class Completion(Strict):
    request_id: UUID
