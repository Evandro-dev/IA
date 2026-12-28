from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Query
from sqlalchemy import or_, select, tuple_

from app.ai.files import create_thread
from app.auth import User
from app.core.dependencies import RT
from app.db.models import Conversation, Message, Project, Resource, Run
from app.db.repositories.audit import notice
from app.db.repositories.ownership import owned
from app.schemas.common import Item
from app.schemas.workspace.conversations import ChatView, EditChat, MessageView, NewConversation
from app.services.memory import invalidate, matches
from app.services.records import purge

router = APIRouter(tags=["library"])
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0, le=1000000)]


def view(chat: Conversation, state: str | None = None):
    return ChatView(
        id=chat.id,
        title=chat.title,
        project_id=chat.project_id,
        pinned=chat.pinned_at is not None,
        archived=chat.archived_at is not None,
        state=state,
    )


@router.get("/conversations")
async def conversations(
    rt: RT,
    user: User,
    project_id: UUID | None = None,
    limit: Limit = 50,
    offset: Offset = 0,
    cursor: UUID | None = None,
    q: Annotated[str, Query(max_length=160)] = "",
    state: Literal["active", "archived", "all"] | None = None,
) -> list[ChatView]:
    query = select(Conversation).where(
        Conversation.owner == user.id, Conversation.removed_at.is_(None)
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
    async with rt.db() as db:
        if project_id:
            await owned(db, Project, user.id, project_id)
        pinned = Conversation.pinned_at.is_not(None)
        if cursor:
            last = await owned(db, Conversation, user.id, cursor)
            query = query.where(
                tuple_(pinned, Conversation.updated_at, Conversation.id)
                < tuple_(last.pinned_at is not None, last.updated_at, last.id)
            )
        rows = await db.scalars(
            query.order_by(pinned.desc(), Conversation.updated_at.desc(), Conversation.id.desc())
            .limit(limit)
            .offset(offset)
        )
        return [view(row) for row in rows]


@router.get("/conversations/{id}")
async def detail(rt: RT, user: User, id: UUID) -> ChatView:
    async with rt.db() as db:
        chat = await owned(db, Conversation, user.id, id)
        state = await db.scalar(
            select(Run.status)
            .where(Run.conversation_id == id, Run.owner == user.id)
            .order_by(Run.created_at.desc(), Run.id.desc())
            .limit(1)
        )
        return view(chat, state)


@router.post("/conversations", status_code=201)
async def create(rt: RT, user: User, body: NewConversation) -> Item:
    async with rt.db.begin() as db:
        if body.project_id:
            await owned(db, Project, user.id, body.project_id)
        row = Conversation(owner=user.id, title=body.title, project_id=body.project_id)
        db.add(row)
        await db.flush()
        notice(db, row, "conversation.created")
        if body.remote_thread:
            row.thread = await create_thread(rt.ai)
            db.add(
                Resource(
                    owner=user.id,
                    conversation_id=row.id,
                    kind="thread",
                    remote=row.thread,
                    name="thread",
                    mime="",
                    size=0,
                )
            )
        return Item.model_validate(row)


@router.get("/conversations/{id}/messages")
async def history(
    rt: RT, user: User, id: UUID, limit: Limit = 50, offset: Offset = 0, before: UUID | None = None
) -> list[MessageView]:
    async with rt.db() as db:
        await owned(db, Conversation, user.id, id)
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
        return [
            MessageView.model_validate(m).model_copy(update={"state": state})
            for m, state in reversed(result.all())
        ]


@router.patch("/conversations/{id}")
async def edit(rt: RT, user: User, id: UUID, body: EditChat) -> ChatView:
    async with rt.db.begin() as db:
        row = await owned(db, Conversation, user.id, id, lock=True)
        if body.title is not None:
            row.title = body.title
        if body.pinned is not None:
            row.pinned_at = datetime.now(UTC) if body.pinned else None
        if body.archived is not None:
            row.archived_at = datetime.now(UTC) if body.archived else None
        if "project_id" in body.model_fields_set and body.project_id != row.project_id:
            if body.project_id:
                await owned(db, Project, user.id, body.project_id)
            await invalidate(db, row)
            row.project_id = body.project_id
        notice(db, row, "conversation.updated")
        return view(row)


@router.delete("/conversations/{id}", status_code=204)
async def remove(rt: RT, user: User, id: UUID):
    async with rt.db.begin() as db:
        row = await owned(db, Conversation, user.id, id, lock=True)
        row.removed_at = datetime.now(UTC)
        notice(db, row, "conversation.removed")
        await purge(db, row)
