import unicodedata
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)


class ProfileInput(Strict):
    full_name: str = Field(min_length=1, max_length=120)
    display_name: str | None = Field(None, max_length=60)
    locale: Literal["pt-BR"] = "pt-BR"

    @field_validator("full_name", "display_name", mode="before")
    @classmethod
    def name(cls, v):
        if isinstance(v, str):
            if any(unicodedata.category(c) in ("Cc", "Cs") for c in v):
                raise ValueError("Nome inválido")
            return v.strip() or None
        return v


class NewPassword(Strict):
    password: SecretStr = Field(min_length=1, max_length=256)
    confirmation: SecretStr = Field(min_length=1, max_length=256)
