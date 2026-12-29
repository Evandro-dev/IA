from fastapi import APIRouter, Request, Response

import app.services.identity.email as use_cases
from app.core.auth import GRANT, clear
from app.core.dependencies import RT, User
from app.schemas.identity.email import Change, Confirm
from app.services.identity.registration import enabled

router = APIRouter(prefix="/me/email", tags=["account"])


@router.post("/start", status_code=202)
async def start(rt: RT, user: User, request: Request, body: Change):
    enabled(rt)
    return await use_cases.start(rt, user, request.cookies.get(GRANT, ""), body)


@router.post("/complete", status_code=204)
async def complete(rt: RT, user: User, request: Request, response: Response, body: Confirm):
    enabled(rt)
    await use_cases.complete(rt, user, request.cookies.get(GRANT, ""), body)
    clear(rt, response)
