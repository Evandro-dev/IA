from uuid import UUID

from sqlalchemy import or_, select, tuple_
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Conversation, Message, Project, Run
from app.db.repositories.memory import matches
from app.db.repositories.ownership import owned


async def list_owned(
    db: AsyncSession,
    owner: UUID,
    project_id: UUID | None,
    limit: int,
    offset: int,
    cursor: UUID | None,
    q: str,
    state: str | None,
):
    query = select(Conversation).where(
        Conversation.owner == owner, Conversation.removed_at.is_(None)
    )
    q = q.strip()
    if project_id:
        query = query.where(Conversation.project_id == project_id)
    mode = state or ("all" if q else "active")
    if mode != "all":
        query = query.where(
            Conversation.archived_at.is_not(None)
            if mode == "archived"
            else Conversation.archived_at.is_(None)
        )
    if q:
        content = (
            select(Message.id)
            .where(Message.conversation_id == Conversation.id, matches(Message.text, q))
            .exists()
        )
        query = query.where(or_(matches(Conversation.title, q), content))
    if project_id:
        await owned(db, Project, owner, project_id)
    pinned = Conversation.pinned_at.is_not(None)
    if cursor:
        last = await owned(db, Conversation, owner, cursor)
        query = query.where(
            tuple_(pinned, Conversation.updated_at, Conversation.id)
            < tuple_(last.pinned_at is not None, last.updated_at, last.id)
        )
    rows = await db.scalars(
        query.order_by(pinned.desc(), Conversation.updated_at.desc(), Conversation.id.desc())
        .limit(limit)
        .offset(offset)
    )

    return rows


async def messages(
    db: AsyncSession, owner: UUID, id: UUID, limit: int, offset: int, before: UUID | None
):
    await owned(db, Conversation, owner, id)
    query = (
        select(Message, Run.status)
        .outerjoin(Run, Message.run_id == Run.id)
        .where(Message.conversation_id == id)
    )
    if before:
        last = await db.scalar(
            select(Message).where(Message.id == before, Message.conversation_id == id)
        )
        if not last:
            from app.domain.exceptions import missing

            raise missing()
        query = query.where(
            tuple_(Message.created_at, Message.id) < tuple_(last.created_at, last.id)
        )
    result = await db.execute(
        query.order_by(Message.created_at.desc(), Message.id.desc()).limit(limit).offset(offset)
    )

    return result.all()


async def latest_state(db: AsyncSession, owner: UUID, id: UUID):
    return await db.scalar(
        select(Run.status)
        .where(Run.conversation_id == id, Run.owner == owner)
        .order_by(Run.created_at.desc(), Run.id.desc())
        .limit(1)
    )


def add_conversation(db: AsyncSession, row: Conversation) -> None:
    db.add(row)


def add_message(db: AsyncSession, row: Message) -> None:
    db.add(row)


async def remove_conversation(db: AsyncSession, row: Conversation) -> None:
    await db.delete(row)
