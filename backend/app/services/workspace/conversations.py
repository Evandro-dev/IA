from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from app.ai.files import create_thread
from app.core.principal import Principal
from app.core.runtime import Runtime
from app.db.models import Conversation, Project, Resource
from app.db.repositories import conversations as store
from app.db.repositories.audit import notice
from app.db.repositories.conversations import add_conversation
from app.db.repositories.ownership import owned
from app.db.repositories.resources import add_resource
from app.schemas.common import Item
from app.schemas.workspace.conversations import ChatView, EditChat, MessageView, NewConversation
from app.services.workspace.memory import invalidate
from app.services.workspace.records import purge


def view(chat: Conversation, state: str | None = None):
    return ChatView(
        id=chat.id,
        title=chat.title,
        project_id=chat.project_id,
        pinned=chat.pinned_at is not None,
        archived=chat.archived_at is not None,
        state=state,
    )


async def conversations(
    rt: Runtime,
    user: Principal,
    project_id: UUID | None = None,
    limit: int = 50,
    offset: int = 0,
    cursor: UUID | None = None,
    q: str = "",
    state: Literal["active", "archived", "all"] | None = None,
) -> list[ChatView]:
    async with rt.db() as db:
        rows = await store.list_owned(db, user.id, project_id, limit, offset, cursor, q, state)
        return [view(row) for row in rows]


async def detail(rt: Runtime, user: Principal, id: UUID) -> ChatView:
    async with rt.db() as db:
        chat = await owned(db, Conversation, user.id, id)
        state = await store.latest_state(db, user.id, id)
        return view(chat, state)


async def create(rt: Runtime, user: Principal, body: NewConversation) -> Item:
    async with rt.db.begin() as db:
        if body.project_id:
            await owned(db, Project, user.id, body.project_id)
        row = Conversation(owner=user.id, title=body.title, project_id=body.project_id)
        add_conversation(db, row)
        await db.flush()
        notice(db, row, "conversation.created")
        if body.remote_thread:
            row.thread = await create_thread(rt.ai)
            add_resource(
                db,
                Resource(
                    owner=user.id,
                    conversation_id=row.id,
                    kind="thread",
                    remote=row.thread,
                    name="thread",
                    mime="",
                    size=0,
                ),
            )
        return Item.model_validate(row)


async def history(
    rt: Runtime,
    user: Principal,
    id: UUID,
    limit: int = 50,
    offset: int = 0,
    before: UUID | None = None,
) -> list[MessageView]:
    async with rt.db() as db:
        result = await store.messages(db, user.id, id, limit, offset, before)
        return [
            MessageView.model_validate(m).model_copy(update={"state": state})
            for m, state in reversed(result)
        ]


async def edit(rt: Runtime, user: Principal, id: UUID, body: EditChat) -> ChatView:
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


async def remove(rt: Runtime, user: Principal, id: UUID):
    async with rt.db.begin() as db:
        row = await owned(db, Conversation, user.id, id, lock=True)
        row.removed_at = datetime.now(UTC)
        notice(db, row, "conversation.removed")
        await purge(db, row)
