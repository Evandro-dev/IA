from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, Index, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Row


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


class Acceptance(Row):
    __tablename__ = "legal_acceptances"
    __table_args__ = (UniqueConstraint("account_id", "kind", "version", "action"),)
    account_id: Mapped[UUID] = mapped_column(ForeignKey("accounts.id", ondelete="RESTRICT"))
    kind: Mapped[str]
    version: Mapped[str]
    document_digest: Mapped[str]
    action: Mapped[str]
