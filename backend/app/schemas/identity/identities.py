from typing import Literal

from app.schemas.identity.base import Strict


class Start(Strict):
    action: Literal[
        "login",
        "link",
        "register",
        "reauthenticate",
        "verify_deletion",
        "cancel_deletion",
        "verify_username",
        "verify_sessions",
    ]
    accepted_version: str | None = None


class Completion(Strict):
    mode: Literal["access", "confirm", "verify_username", "verify_sessions"] = "confirm"
