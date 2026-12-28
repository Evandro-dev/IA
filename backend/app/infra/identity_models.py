"""Short-lived proof material is separate from user-facing jobs."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, Index, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.infra.models import Base, Row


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


class RecoveryEmail(Base):
    __tablename__ = "recovery_emails"
    account_id: Mapped[UUID] = mapped_column(
        ForeignKey("accounts.id", ondelete="RESTRICT"), primary_key=True
    )
    address: Mapped[str]
    verified_at: Mapped[datetime]


class PendingSignup(Row):
    __tablename__ = "pending_signups"
    expires_at: Mapped[datetime] = mapped_column(index=True)
    address: Mapped[str]
    full_name: Mapped[str]
    __table_args__ = (
        CheckConstraint(
            "(password_hash IS NOT NULL AND provider IS NULL AND issuer IS NULL AND subject IS NULL) OR (password_hash IS NULL AND provider IS NOT NULL AND issuer IS NOT NULL AND subject IS NOT NULL)",
            name="ck_signup_method",
        ),
    )
    provider: Mapped[str | None]
    issuer: Mapped[str | None]
    subject: Mapped[str | None]
    password_hash: Mapped[str | None]
    browser_digest: Mapped[str] = mapped_column(unique=True)
    version: Mapped[str]


class Challenge(Row):
    __tablename__ = "identity_challenges"
    __table_args__ = (Index("ix_challenge_destination", "destination", "purpose"),)
    account_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("accounts.id", ondelete="RESTRICT"), index=True
    )
    purpose: Mapped[str]
    destination: Mapped[str]
    address: Mapped[str]
    token_digest: Mapped[str] = mapped_column(unique=True)
    security_version: Mapped[int | None]
    parent_id: Mapped[UUID | None]
    csrf_digest: Mapped[str | None]
    expires_at: Mapped[datetime] = mapped_column(index=True)
    consumed_at: Mapped[datetime | None]
    revoked_at: Mapped[datetime | None]
    completion_key: Mapped[UUID | None]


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


class Acceptance(Row):
    __tablename__ = "legal_acceptances"
    __table_args__ = (UniqueConstraint("account_id", "kind", "version", "action"),)
    account_id: Mapped[UUID] = mapped_column(ForeignKey("accounts.id", ondelete="RESTRICT"))
    kind: Mapped[str]
    version: Mapped[str]
    document_digest: Mapped[str]
    action: Mapped[str]


class ExternalIdentity(Row):
    __tablename__ = "external_identities"
    __table_args__ = (
        UniqueConstraint("issuer", "subject"),
        UniqueConstraint("account_id", "provider"),
    )
    account_id: Mapped[UUID] = mapped_column(
        ForeignKey("accounts.id", ondelete="RESTRICT"), index=True
    )
    provider: Mapped[str]
    issuer: Mapped[str]
    subject: Mapped[str]
    last_used_at: Mapped[datetime | None]
