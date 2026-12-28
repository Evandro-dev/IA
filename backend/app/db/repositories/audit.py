from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import Owned
from app.db.models import Audit


def record(db: AsyncSession, owner: UUID, target: UUID, event: str) -> None:
    db.add(Audit(owner=owner, target=target, event=event))


def notice(db: AsyncSession, row: Owned, event: str):
    record(db, row.owner, row.id, event)
