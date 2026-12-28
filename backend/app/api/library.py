from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Query

import app.services.workspace.conversations as use_cases
from app.auth import User
from app.core.dependencies import RT
from app.schemas.common import Item
from app.schemas.workspace.conversations import ChatView, EditChat, MessageView, NewConversation

router = APIRouter(tags=["library"])
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0, le=1000000)]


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
    return await use_cases.conversations(rt, user, project_id, limit, offset, cursor, q, state)


@router.get("/conversations/{id}")
async def detail(rt: RT, user: User, id: UUID) -> ChatView:
    return await use_cases.detail(rt, user, id)


@router.post("/conversations", status_code=201)
async def create(rt: RT, user: User, body: NewConversation) -> Item:
    return await use_cases.create(rt, user, body)


@router.get("/conversations/{id}/messages")
async def history(
    rt: RT, user: User, id: UUID, limit: Limit = 50, offset: Offset = 0, before: UUID | None = None
) -> list[MessageView]:
    return await use_cases.history(rt, user, id, limit, offset, before)


@router.patch("/conversations/{id}")
async def edit(rt: RT, user: User, id: UUID, body: EditChat) -> ChatView:
    return await use_cases.edit(rt, user, id, body)


@router.delete("/conversations/{id}", status_code=204)
async def remove(rt: RT, user: User, id: UUID):
    return await use_cases.remove(rt, user, id)
