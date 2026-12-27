from datetime import datetime
from typing import ClassVar
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, UniqueConstraint, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    type_annotation_map: ClassVar = {datetime: DateTime(timezone=True), dict[str, object]: JSONB}


class Row(Base):
    __abstract__ = True
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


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


class Owned(Row):
    __abstract__ = True
    owner: Mapped[UUID] = mapped_column(ForeignKey("accounts.id", ondelete="RESTRICT"), index=True)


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


class Project(Owned):
    __tablename__ = "projects"
    title: Mapped[str]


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


class Task(Owned):
    __tablename__ = "tasks"
    __table_args__ = (
        CheckConstraint("state IN ('pending','queued','running','cancelled','failed','done')"),
        Index("ix_task_queue", "state", "available_at"),
    )
    project_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("projects.id", ondelete="RESTRICT"), index=True
    )
    kind: Mapped[str]
    state: Mapped[str]
    payload: Mapped[dict[str, object]]
    result: Mapped[dict[str, object] | None]
    attempts: Mapped[int] = mapped_column(default=0)
    available_at: Mapped[datetime] = mapped_column(server_default=func.now())
    failure: Mapped[str | None]
    lease: Mapped[UUID | None]


class Audit(Owned):
    __tablename__ = "audit"
    target: Mapped[UUID] = mapped_column(index=True)
    event: Mapped[str]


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
for record, column in (
    (Conversation, Conversation.title),
    (Message, Message.text),
    (Memory, Memory.text),
):
    for lang in ("simple", "portuguese"):
        Index(
            f"ix_{record.__tablename__}_{lang}",
            func.to_tsvector(text(f"'{lang}'::regconfig"), column),
            postgresql_using="gin",
        )
