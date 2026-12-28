"""PostgreSQL owns manual memory. Queries always operate inside one account."""

import re
from uuid import UUID

from sqlalchemy import and_, case, delete, func, or_, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.db.models import Conversation, Memory, Project, Run, Summary
from app.db.repositories.ownership import idle, owned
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


async def invalidate(db: AsyncSession, chat: Conversation):
    await idle(db, chat.id)
    chat.previous = chat.thread = chat.container = None
    await db.execute(delete(Summary).where(Summary.conversation_id == chat.id))


async def scope(
    db: AsyncSession, owner: UUID, chat_id: UUID | None, project_id: UUID | None, *, write=False
):
    if chat_id and project_id:
        raise Fault(422, "scope", "Escolha apenas um escopo.")
    if chat_id:
        chat = await owned(db, Conversation, owner, chat_id, lock=write)
        if write:
            await invalidate(db, chat)
    else:
        if project_id:
            await owned(db, Project, owner, project_id, lock=write)
        if write:
            # The account lock held by the caller also serializes new runs. Avoid loading
            # every historical conversation or issuing two queries per chat on global edits.
            chats = select(Conversation.id).where(
                Conversation.owner == owner, Conversation.removed_at.is_(None)
            )
            if project_id:
                chats = chats.where(Conversation.project_id == project_id)
            if await db.scalar(
                select(Run.id)
                .where(Run.status == "running", Run.conversation_id.in_(chats))
                .limit(1)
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
                .values(
                    previous=None, thread=None, container=None, updated_at=Conversation.updated_at
                )
            )
            await db.execute(delete(Summary).where(Summary.conversation_id.in_(chats)))
    return and_(
        Memory.owner == owner, Memory.project_id == project_id, Memory.conversation_id == chat_id
    )


async def retrieve(db: AsyncSession, chat: Conversation, prompt: str) -> list[str]:
    terms = list(dict.fromkeys(re.findall(r"[\w]{3,}", prompt.casefold())))[:24]
    terms = [
        t
        for t in terms
        if t
        not in {
            "que",
            "com",
            "para",
            "dos",
            "das",
            "uma",
            "qual",
            "como",
            "meu",
            "minha",
            "por",
            "mais",
            "the",
            "and",
        }
    ]
    phrase = " OR ".join(terms) or "preferências"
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
    seen = set()
    result = []
    for row in rows:
        normalized = " ".join(row.text.casefold().split())
        if normalized not in seen:
            seen.add(normalized)
            result.append(f"{row.key}: {row.text}")
    return result
