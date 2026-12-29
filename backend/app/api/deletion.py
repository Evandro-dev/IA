from fastapi import APIRouter, Request, Response

import app.services.identity.deletion_access as use_cases
from app.api.cookies import clear, source
from app.core.dependencies import RT, User
from app.core.rate_limit import throttle
from app.schemas.identity.auth import Login
from app.schemas.identity.deletion import Confirm
from app.services.identity.deletion import schedule

router = APIRouter(tags=["account"])


@router.get("/me/deletion")
async def consequences(rt: RT, user: User):
    return await use_cases.consequences(rt, user)


@router.post("/me/deletion", status_code=202)
async def request_deletion(body: Confirm, rt: RT, user: User, response: Response):
    await throttle(rt, "deletion:" + str(user.id), 5, 300)
    due = await schedule(rt, user.id, user.session)
    clear(rt, response)
    return {"due_at": due}


@router.post("/auth/deletion/cancel", status_code=204)
async def cancel_deletion(body: Login, rt: RT, request: Request):
    return await use_cases.cancel_deletion(body, rt, source(request))
