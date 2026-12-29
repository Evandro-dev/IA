from uuid import UUID

from fastapi import APIRouter, Response

import app.services.identity.devices as use_cases
from app.api.cookies import clear
from app.auth import User
from app.core.dependencies import RT

router = APIRouter(tags=["account"])


@router.get("/me/security-events")
async def security_events(rt: RT, user: User):
    return await use_cases.security_events(rt, user)


@router.get("/me/sessions")
async def devices(rt: RT, user: User):
    return await use_cases.devices(rt, user)


@router.delete("/me/sessions/{id}", status_code=204)
async def revoke(id: UUID, rt: RT, user: User, response: Response):
    await use_cases.revoke(id, rt, user)
    if id == user.session:
        clear(rt, response)


@router.delete("/me/sessions", status_code=204)
async def revoke_all(rt: RT, user: User, response: Response, keep_current: bool = False):
    await use_cases.revoke_all(rt, user, keep_current)
    if not keep_current:
        clear(rt, response)
