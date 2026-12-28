from uuid import UUID

from fastapi import APIRouter

import app.services.workspace.tasks as use_cases
from app.auth import User
from app.core.dependencies import RT
from app.schemas.workspace.tasks import TaskAction, TaskInput

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.post("", status_code=201)
async def create(rt: RT, user: User, body: TaskInput):
    return await use_cases.create(rt, user, body)


@router.get("")
async def history(rt: RT, user: User, project_id: UUID | None = None):
    return await use_cases.history(rt, user, project_id)


@router.get("/{id}/events")
async def audit(rt: RT, user: User, id: UUID):
    return await use_cases.audit(rt, user, id)


@router.patch("/{id}")
async def transition(rt: RT, user: User, id: UUID, body: TaskAction):

    return await use_cases.transition(rt, user, id, body)


@router.get("/maintenance")
async def maintenance(rt: RT, user: User):
    return await use_cases.maintenance(rt, user)


@router.post("/maintenance/{id}/retry")
async def retry(rt: RT, user: User, id: UUID):
    return await use_cases.retry(rt, user, id)
