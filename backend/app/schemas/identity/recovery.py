from pydantic import Field

from app.schemas.identity.base import Strict


class RecoveryProof(Strict):
    proof_csrf: str = Field(min_length=40, max_length=64)
