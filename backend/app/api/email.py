from fastapi import APIRouter, Request, Response

import app.services.identity.email as use_cases
from app.api.cookies import clear
from app.api.registration import enabled
from app.auth import User
from app.core.dependencies import RT
from app.schemas.identity.email import Change, Confirm

router = APIRouter(prefix="/me/email", tags=["account"])


@router.post("/start", status_code=202)
async def start(rt: RT, user: User, request: Request, body: Change):
    enabled(rt)
    return await use_cases.start(rt, user, request.cookies.get("ia_grant", ""), body)


@router.post("/complete", status_code=204)
async def complete(rt: RT, user: User, request: Request, response: Response, body: Confirm):
    enabled(rt)
    await use_cases.complete(rt, user, request.cookies.get("ia_grant", ""), body)
    clear(rt, response)
