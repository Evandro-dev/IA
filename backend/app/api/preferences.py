from fastapi import APIRouter

import app.services.identity.preferences as use_cases
from app.auth import User
from app.core.dependencies import RT
from app.schemas.identity.preferences import Preferences

router = APIRouter(tags=["preferences"])


@router.get("/settings")
async def settings(rt: RT, user: User) -> Preferences:
    return await use_cases.settings(rt, user)


@router.put("/settings")
async def update(rt: RT, user: User, body: Preferences) -> Preferences:
    return await use_cases.update(rt, user, body)
