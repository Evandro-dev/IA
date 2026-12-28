from datetime import datetime

from sqlalchemy import Index
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Owned


class Session(Owned):
    __tablename__ = "sessions"
    __table_args__ = (Index("ix_session_owner_expiry", "owner", "expires_at"),)
    security_version: Mapped[int] = mapped_column(server_default="1")
    last_seen_at: Mapped[datetime | None]
    authenticated_at: Mapped[datetime | None]
    reauth_until: Mapped[datetime | None]
    reauth_purpose: Mapped[str | None]
    client_label: Mapped[str | None]
    method: Mapped[str] = mapped_column(server_default="password")
    digest: Mapped[str] = mapped_column(unique=True)
    csrf: Mapped[str]
    expires_at: Mapped[datetime] = mapped_column(index=True)
    calls: Mapped[int] = mapped_column(default=0)
