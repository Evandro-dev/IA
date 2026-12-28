from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, Index, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Owned


class Task(Owned):
    __tablename__ = "tasks"
    __table_args__ = (
        CheckConstraint("state IN ('pending','queued','running','cancelled','failed','done')"),
        Index("ix_task_queue", "state", "available_at"),
    )
    project_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("projects.id", ondelete="RESTRICT"), index=True
    )
    kind: Mapped[str]
    state: Mapped[str]
    payload: Mapped[dict[str, object]]
    result: Mapped[dict[str, object] | None]
    attempts: Mapped[int] = mapped_column(default=0)
    available_at: Mapped[datetime] = mapped_column(server_default=func.now())
    failure: Mapped[str | None]
    lease: Mapped[UUID | None]
