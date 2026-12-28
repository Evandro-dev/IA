from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, Index, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, Row


class Account(Row):
    __tablename__ = "accounts"
    __table_args__ = (
        Index("uq_accounts_username_lower", func.lower(text("username")), unique=True),
        CheckConstraint("status IN ('active','disabled')"),
        CheckConstraint("password_policy IN ('legacy','nfc')"),
    )
    status: Mapped[str] = mapped_column(server_default="active")
    security_version: Mapped[int] = mapped_column(server_default="1")
    preferences_version: Mapped[int] = mapped_column(server_default="1")
    password_policy: Mapped[str] = mapped_column(server_default="legacy")
    username_changed_at: Mapped[datetime | None]
    password_changed_at: Mapped[datetime | None]
    username: Mapped[str] = mapped_column(unique=True)
    password_hash: Mapped[str | None]
    admin: Mapped[bool] = mapped_column(default=False)
    preferences: Mapped[dict[str, object]] = mapped_column(default=dict)


class Profile(Base):
    __tablename__ = "account_profiles"
    account_id: Mapped[UUID] = mapped_column(
        ForeignKey("accounts.id", ondelete="RESTRICT"), primary_key=True
    )
    full_name: Mapped[str]
    display_name: Mapped[str | None]
    locale: Mapped[str] = mapped_column(server_default="pt-BR")
    time_zone: Mapped[str] = mapped_column(server_default="UTC")
    version: Mapped[int] = mapped_column(server_default="1")
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())


class Email(Base):
    __tablename__ = "account_emails"
    account_id: Mapped[UUID] = mapped_column(
        ForeignKey("accounts.id", ondelete="RESTRICT"), primary_key=True
    )
    address: Mapped[str]
    comparison_key: Mapped[str] = mapped_column(unique=True)
    verified_at: Mapped[datetime]
