from dataclasses import dataclass
from uuid import UUID

from app.schemas.identity.auth import Identity


@dataclass(frozen=True)
class Principal:
    id: UUID
    session: UUID
    identity: Identity
