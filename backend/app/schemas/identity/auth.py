from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, SecretStr, model_validator

from app.domain.types import Username


class Login(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    username: Username | None = None
    identifier: str | None = Field(None, min_length=1, max_length=254)

    @model_validator(mode="after")
    def single_identifier(self):
        if (self.username is None) == (self.identifier is None):
            raise ValueError("Informe um identificador.")
        return self

    password: SecretStr = Field(min_length=1, max_length=256)


class Identity(BaseModel):
    id: UUID | None = None
    display_name: str | None = None
    expires_at: datetime | None = None
    method: str = "password"
    has_password: bool = True
    username: str
    admin: bool
    csrf: str
