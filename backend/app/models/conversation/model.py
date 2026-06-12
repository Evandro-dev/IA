from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, TYPE_CHECKING

from sqlalchemy import Index, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, TIMESTAMP, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.settings.db.postgreSQL import Base

if TYPE_CHECKING:
    from app.models.memory_item import MemoryItem
    from app.models.message import Message


class Conversation(Base):
    __tablename__ = "conversations"
    __table_args__ = (
        Index("ix_conversations_openai_conversation_id", "openai_conversation_id"),
        Index("ix_conversations_last_response_id", "last_response_id"),
        Index("ix_conversations_state_mode", "state_mode"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    state_mode: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="previous_response_id",
    )

    openai_conversation_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    last_response_id: Mapped[str | None] = mapped_column(String(255), nullable=True)

    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)

    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    messages: Mapped[list["Message"]] = relationship(
        "Message",
        back_populates="conversation",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    memory_items: Mapped[list["MemoryItem"]] = relationship(
        "MemoryItem",
        back_populates="conversation",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        return (
            f"Conversation(id={self.id!s}, state_mode={self.state_mode!r}, "
            f"openai_conversation_id={self.openai_conversation_id!r})"
        )
