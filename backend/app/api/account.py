from fastapi import APIRouter, Response

import app.services.identity.account as use_cases
from app.api.cookies import cookie
from app.core.dependencies import RT, User
from app.core.rate_limit import throttle
from app.schemas.identity.account import ChangePassword, EditProfile, Reauth, UsernameChange
from app.schemas.identity.auth import Identity
from app.services.identity.names import rename

router = APIRouter(tags=["account"])


@router.patch("/me/username")
async def update_username(rt: RT, user: User, body: UsernameChange) -> Identity:
    await throttle(rt, "username:" + str(user.id), 5, 300)
    return await rename(rt, user.id, user.session, body.username)


@router.get("/me")
async def me(rt: RT, user: User):
    return await use_cases.me(rt, user)


@router.patch("/me")
async def edit(rt: RT, user: User, body: EditProfile):
    return await use_cases.edit(rt, user, body)


@router.post("/auth/reauthenticate")
async def reauth(rt: RT, user: User, response: Response, body: Reauth) -> Identity:
    view, token = await use_cases.reauth(rt, user, body)
    cookie(rt, response, token, view)
    return view


@router.post("/me/password")
async def password(rt: RT, user: User, response: Response, body: ChangePassword) -> Identity:
    view, token = await use_cases.password(rt, user, body)
    cookie(rt, response, token, view)
    return view
