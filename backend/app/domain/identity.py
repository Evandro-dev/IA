import unicodedata
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from email_validator import EmailNotValidError, validate_email
from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator

from app.domain.contracts import Fault


def address(value: str) -> str:
    try:
        result = validate_email(value.strip(), allow_smtputf8=False, check_deliverability=False)
        if result.ascii_email:
            return result.ascii_email
    except EmailNotValidError:
        pass
    raise Fault(422, "email", "Informe um e-mail válido.")


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)


class ProfileInput(Strict):
    full_name: str = Field(min_length=1, max_length=120)
    display_name: str | None = Field(None, max_length=60)
    time_zone: str = Field("UTC", min_length=1, max_length=80)
    locale: Literal["pt-BR"] = "pt-BR"

    @field_validator("full_name", "display_name", mode="before")
    @classmethod
    def name(cls, v):
        if isinstance(v, str):
            if any(unicodedata.category(c) in ("Cc", "Cs") for c in v):
                raise ValueError("Nome inválido")
            return v.strip() or None
        return v

    @field_validator("time_zone")
    @classmethod
    def zone(cls, v: str):
        try:
            ZoneInfo(v)
        except (ValueError, ZoneInfoNotFoundError):
            raise ValueError("Fuso inválido") from None
        return v


class NewPassword(Strict):
    password: SecretStr = Field(min_length=1, max_length=256)
    confirmation: SecretStr = Field(min_length=1, max_length=256)
