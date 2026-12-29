from uuid import UUID

from sqlalchemy import or_, select, tuple_
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Conversation, Message, Project, Run, Summary


def history(chat: Conversation, provider: str):
    return (
        select(Message)
        .outerjoin(Run, Message.run_id == Run.id)
        .where(
            Message.conversation_id == chat.id,
            or_(
                (Run.status == "done") & (Run.provider == provider),
                (Message.run_id.is_(None)) & (provider == "openai"),
            ),
        )
    )


async def older_messages(
    db: AsyncSession, chat: Conversation, provider: str, boundary: Message, summary: Summary | None
):
    key = tuple_(Message.created_at, Message.id)
    base = history(chat, provider).where(key < tuple_(boundary.created_at, boundary.id))
    if summary:
        base = base.where(key > tuple_(summary.last_at, summary.last_id))
    older = list(await db.scalars(base.order_by(Message.created_at, Message.id).limit(64)))
    return older


async def summary(db: AsyncSession, chat_id: UUID):
    return await db.scalar(select(Summary).where(Summary.conversation_id == chat_id))


async def has_boundary(db: AsyncSession, summary: Summary, chat_id: UUID):
    return await db.scalar(
        select(Message.id).where(
            Message.id == summary.last_id,
            Message.conversation_id == chat_id,
            Message.created_at == summary.last_at,
        )
    )


async def recent(db: AsyncSession, chat: Conversation, provider: str, limit: int):
    return await db.scalars(
        history(chat, provider).order_by(Message.created_at.desc(), Message.id.desc()).limit(limit)
    )


async def project_title(db: AsyncSession, chat: Conversation):
    return await db.scalar(
        select(Project.title).where(Project.owner == chat.owner, Project.id == chat.project_id)
    )


def add_summary(db: AsyncSession, row: Summary) -> None:
    db.add(row)


async def remove_summary(db: AsyncSession, row: Summary) -> None:
    await db.delete(row)
