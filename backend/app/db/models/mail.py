from datetime import datetime
from uuid import UUID

from sqlalchemy import ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Row


class Outbox(Row):
    __tablename__ = "mail_outbox"
    __table_args__ = (UniqueConstraint("provider", "external_id", name="uq_mail_provider_id"),)
    provider: Mapped[str | None]
    external_id: Mapped[str | None]
    template_version: Mapped[str] = mapped_column(server_default="1")
    available_at: Mapped[datetime] = mapped_column(server_default=func.now())
    account_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("accounts.id", ondelete="RESTRICT"), index=True
    )
    address: Mapped[str]
    purpose: Mapped[str]
    parent_id: Mapped[UUID | None]
    security_version: Mapped[int | None]
    state: Mapped[str] = mapped_column(server_default="queued", index=True)
    attempts: Mapped[int] = mapped_column(server_default="0")
    expires_at: Mapped[datetime]
    claimed_at: Mapped[datetime | None]
    failure: Mapped[str | None]


class Attempt(Row):
    __tablename__ = "mail_attempts"
    __table_args__ = (UniqueConstraint("outbox_id", "ordinal"),)
    outbox_id: Mapped[UUID] = mapped_column(
        ForeignKey("mail_outbox.id", ondelete="CASCADE"), index=True
    )
    provider: Mapped[str]
    state: Mapped[str]
    ordinal: Mapped[int]
    latency_ms: Mapped[int | None]
    error: Mapped[str | None]


class MailEvent(Row):
    __tablename__ = "mail_events"
    __table_args__ = (UniqueConstraint("provider", "event_id"),)
    outbox_id: Mapped[UUID] = mapped_column(
        ForeignKey("mail_outbox.id", ondelete="CASCADE"), index=True
    )
    provider: Mapped[str]
    state: Mapped[str]
    event_id: Mapped[str]
