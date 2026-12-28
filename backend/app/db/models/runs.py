from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, Index, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Owned


class Run(Owned):
    __tablename__ = "runs"
    __table_args__ = (
        UniqueConstraint("owner", "request_id"),
        CheckConstraint("input_tokens>=0 AND output_tokens>=0 AND cached_tokens>=0"),
        Index("ix_runs_status", "status", "created_at"),
    )
    provider: Mapped[str] = mapped_column(server_default="openai")
    request_id: Mapped[UUID]
    conversation_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("conversations.id", ondelete="SET NULL"), index=True
    )
    model: Mapped[str]
    status: Mapped[str]
    input_tokens: Mapped[int] = mapped_column(default=0)
    output_tokens: Mapped[int] = mapped_column(default=0)
    cached_tokens: Mapped[int] = mapped_column(default=0)
    estimated_microusd: Mapped[int | None]
    finished_at: Mapped[datetime | None]


Index(
    "uq_running_conversation",
    Run.conversation_id,
    unique=True,
    postgresql_where=Run.status == "running",
)
