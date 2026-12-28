from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, Index, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Owned, Row
from app.db.search import index_text


class Conversation(Owned):
    __tablename__ = "conversations"
    project_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("projects.id", ondelete="RESTRICT"), index=True
    )
    title: Mapped[str]
    removed_at: Mapped[datetime | None] = mapped_column(index=True)
    pinned_at: Mapped[datetime | None]
    archived_at: Mapped[datetime | None]
    previous: Mapped[str | None]
    thread: Mapped[str | None]
    container: Mapped[str | None]
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), index=True)


class Message(Row):
    __tablename__ = "messages"
    __table_args__ = (
        CheckConstraint("role IN ('user','assistant')"),
        Index("ix_history", "conversation_id", "created_at", "id"),
    )
    conversation_id: Mapped[UUID] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE")
    )
    run_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("runs.id", ondelete="SET NULL"), index=True
    )
    role: Mapped[str]
    text: Mapped[str]
    details: Mapped[dict[str, object]] = mapped_column(default=dict)


Index(
    "ix_recent",
    Conversation.owner,
    Conversation.archived_at,
    Conversation.updated_at.desc(),
    Conversation.id.desc(),
)
Index(
    "ix_project_recent",
    Conversation.owner,
    Conversation.project_id,
    Conversation.updated_at.desc(),
    Conversation.id.desc(),
)

index_text("conversations", Conversation.title)
index_text("messages", Message.text)
