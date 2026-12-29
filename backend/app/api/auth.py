from typing import Annotated

from fastapi import APIRouter, Request, Response, Security

from app.api.cookies import clear, cookie, source
from app.core.auth import COOKIE, session_cookie
from app.core.dependencies import RT, User, get_current_user
from app.domain.exceptions import Fault
from app.schemas.identity.auth import Identity, Login
from app.services.identity import login as access

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login")
async def login(payload: Login, request: Request, response: Response, rt: RT) -> Identity:
    view, token = await access.login(
        rt,
        payload,
        source(request),
        request.headers.get("user-agent", ""),
        request.cookies.get(COOKIE),
    )
    cookie(rt, response, token, view)
    return view


@router.get("/session")
async def current(
    request: Request,
    rt: RT,
    token: Annotated[str | None, Security(session_cookie)],
    optional: bool = False,
) -> Identity | None:
    try:
        return (await get_current_user(request, rt, token)).identity
    except Fault as exc:
        # Browser bootstrap can see a cookie from a revoked or idle session.
        if optional and exc.status == 401:
            return None
        raise


@router.delete("/session", status_code=204)
async def logout(response: Response, user: User, rt: RT):
    await access.logout(rt, user)
    clear(rt, response)
