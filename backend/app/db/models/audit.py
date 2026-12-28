from uuid import UUID

from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Owned


class Audit(Owned):
    __tablename__ = "audit"
    target: Mapped[UUID] = mapped_column(index=True)
    event: Mapped[str]
