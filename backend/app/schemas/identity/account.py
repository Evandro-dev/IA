from typing import Literal

from pydantic import Field, SecretStr, StrictBool, field_validator

from app.schemas.identity.base import NewPassword, ProfileInput, Strict


class EditProfile(ProfileInput):
    version: int = Field(ge=0)


class Reauth(Strict):
    password: SecretStr = Field(min_length=1, max_length=256)
    purpose: Literal["sessions", "email", "identity", "username", "recovery", "deletion"]


class UsernameChange(Strict):
    username: str = Field(min_length=3, max_length=20)
    confirm: StrictBool

    @field_validator("confirm")
    @classmethod
    def confirmed(cls, value: bool):
        if not value:
            raise ValueError("Confirme a mudança do nome de usuário.")
        return value


class ChangePassword(NewPassword):
    current: SecretStr = Field(min_length=1, max_length=256)
