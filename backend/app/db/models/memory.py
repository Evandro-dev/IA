from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, Index, UniqueConstraint, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Owned, Row
from app.db.search import index_text


class Memory(Owned):
    __tablename__ = "memory_items"
    __table_args__ = (
        UniqueConstraint("conversation_id", "key"),
        CheckConstraint(
            "conversation_id IS NULL OR project_id IS NULL", name="memory_single_scope"
        ),
        Index(
            "uq_memory_global",
            "owner",
            "key",
            unique=True,
            postgresql_where=text("project_id IS NULL AND conversation_id IS NULL"),
        ),
        Index(
            "uq_memory_project",
            "project_id",
            "key",
            unique=True,
            postgresql_where=text("project_id IS NOT NULL"),
        ),
    )
    project_id: Mapped[UUID | None] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"))
    version: Mapped[int] = mapped_column(server_default="1")
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now())
    origin: Mapped[str] = mapped_column(server_default="manual")
    conversation_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE")
    )
    key: Mapped[str]
    text: Mapped[str]


class Summary(Row):
    __tablename__ = "summaries"
    conversation_id: Mapped[UUID] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"), unique=True
    )
    first_id: Mapped[UUID]
    last_id: Mapped[UUID]
    last_at: Mapped[datetime]
    version: Mapped[int]
    text: Mapped[str]
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now())


index_text("memory_items", Memory.text)
