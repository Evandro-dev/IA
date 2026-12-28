from app.schemas.identity.base import Strict
from app.schemas.identity.registration import Destination


class Change(Destination):
    proof_csrf: str | None = None


class Confirm(Strict):
    proof_csrf: str
