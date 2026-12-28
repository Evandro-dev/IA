from app.db.repositories import memory as store

"""PostgreSQL owns manual memory. Queries always operate inside one account."""

import re
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Conversation, Project
from app.db.repositories.ownership import idle, owned
from app.domain.exceptions import Fault


async def invalidate(db: AsyncSession, chat: Conversation):
    await idle(db, chat.id)
    chat.previous = chat.thread = chat.container = None
    await store.clear_summary(db, chat.id)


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
            await store.invalidate_scope(db, owner, project_id)
    return store.by_scope(owner, chat_id, project_id)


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
    rows = await store.search(db, chat, phrase)
    seen = set()
    result = []
    for row in rows:
        normalized = " ".join(row.text.casefold().split())
        if normalized not in seen:
            seen.add(normalized)
            result.append(f"{row.key}: {row.text}")
    return result
