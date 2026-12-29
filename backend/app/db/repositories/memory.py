from uuid import UUID

from sqlalchemy import and_, case, delete, func, or_, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.db.models import Conversation, Memory, Run, Summary
from app.domain.exceptions import Fault


def matches(column, query: str):
    return or_(
        *[
            func.to_tsvector(text(f"'{language}'::regconfig"), column).bool_op("@@")(
                func.websearch_to_tsquery(text(f"'{language}'::regconfig"), query)
            )
            for language in ("simple", "portuguese")
        ]
    )


async def search(db: AsyncSession, chat: Conversation, phrase: str):
    item = aliased(Memory)

    def visible(model):
        return and_(
            model.owner == chat.owner,
            or_(
                model.conversation_id == chat.id,
                and_(
                    model.conversation_id.is_(None),
                    or_(model.project_id.is_(None), model.project_id == chat.project_id),
                ),
            ),
        )

    def priority(model):
        return case(
            (model.conversation_id.is_not(None), 2), (model.project_id.is_not(None), 1), else_=0
        )

    replaced = (
        select(item.id)
        .where(visible(item), item.key == Memory.key, priority(item) > priority(Memory))
        .exists()
    )
    rows = await db.scalars(
        select(Memory)
        .where(
            visible(Memory),
            ~replaced,
            or_(
                matches(Memory.text, phrase),
                matches(Memory.key, phrase),
                Memory.key.startswith("sempre_", autoescape=True),
            ),
        )
        .order_by(priority(Memory).desc(), Memory.updated_at.desc(), Memory.id)
        .limit(12)
    )
    return rows


async def invalidate_scope(db: AsyncSession, owner: UUID, project_id: UUID | None):
    chats = select(Conversation.id).where(
        Conversation.owner == owner, Conversation.removed_at.is_(None)
    )
    if project_id:
        chats = chats.where(Conversation.project_id == project_id)
    if await db.scalar(
        select(Run.id).where(Run.status == "running", Run.conversation_id.in_(chats)).limit(1)
    ):
        raise Fault(409, "busy", "Aguarde a execução atual ou cancele-a.")
    await db.execute(
        update(Conversation)
        .where(
            Conversation.id.in_(chats),
            or_(
                Conversation.previous.is_not(None),
                Conversation.thread.is_not(None),
                Conversation.container.is_not(None),
            ),
        )
        .values(previous=None, thread=None, container=None, updated_at=Conversation.updated_at)
    )
    await db.execute(delete(Summary).where(Summary.conversation_id.in_(chats)))


async def clear_summary(db: AsyncSession, chat_id: UUID):
    await db.execute(delete(Summary).where(Summary.conversation_id == chat_id))


def by_scope(owner: UUID, chat_id: UUID | None, project_id: UUID | None):
    return and_(
        Memory.owner == owner, Memory.project_id == project_id, Memory.conversation_id == chat_id
    )


async def read_notes(db: AsyncSession, condition, *, details: bool = False):
    fields = (
        (Memory.key, Memory.text, Memory.version, Memory.updated_at, Memory.origin)
        if details
        else (Memory.key, Memory.text)
    )
    return await db.execute(select(*fields).where(condition).order_by(Memory.key))


async def locked(db: AsyncSession, condition, key: str):
    return await db.scalar(select(Memory).where(condition, Memory.key == key).with_for_update())


def add_memory(db: AsyncSession, row: Memory) -> None:
    db.add(row)


async def remove_memory(db: AsyncSession, row: Memory) -> None:
    await db.delete(row)
