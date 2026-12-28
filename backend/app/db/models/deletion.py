from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class AccountDeletion(Base):
    # This record must survive the account and contains no contact information.
    __tablename__ = "account_deletions"
    __table_args__ = (
        CheckConstraint("state IN ('pending','purging','complete')", name="ck_deletion_state"),
    )
    account_id: Mapped[UUID] = mapped_column(primary_key=True)
    due_at: Mapped[datetime]
    next_attempt: Mapped[datetime] = mapped_column(index=True)
    state: Mapped[str]
    completed_at: Mapped[datetime | None]
