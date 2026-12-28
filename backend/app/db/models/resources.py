from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Owned


class Resource(Owned):
    __tablename__ = "resources"
    __table_args__ = (UniqueConstraint("owner", "remote", "kind"), CheckConstraint("size >= 0"))
    conversation_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("conversations.id", ondelete="RESTRICT"), index=True
    )
    digest: Mapped[str | None] = mapped_column(index=True)
    project_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("projects.id", ondelete="RESTRICT"), index=True
    )
    saved: Mapped[bool] = mapped_column(server_default="false")
    remote_expires_at: Mapped[datetime | None]
    kind: Mapped[str]
    remote: Mapped[str]
    parent: Mapped[str | None]
    name: Mapped[str]
    mime: Mapped[str]
    size: Mapped[int]
    expires_at: Mapped[datetime | None] = mapped_column(index=True)
    deleting: Mapped[bool] = mapped_column(default=False)
