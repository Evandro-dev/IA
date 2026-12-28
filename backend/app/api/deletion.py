from typing import Literal

from fastapi import APIRouter, Request, Response

from app.api.auth import clear, login_query, source
from app.auth import User, throttle
from app.core.dependencies import RT
from app.domain.contracts import Login
from app.domain.identity import Strict
from app.infra.models import Account
from app.services.identity.credentials import verify_secret
from app.services.identity.deletion import cancel_locked, last_admin, schedule
from app.services.identity.sessions import digest, unauthorized

router = APIRouter(tags=["account"])


class Confirm(Strict):
    confirmation: Literal["EXCLUIR"]


@router.get("/me/deletion")
async def consequences(rt: RT, user: User):
    async with rt.db() as db:
        account = await db.get(Account, user.id)
        if not account:
            raise unauthorized()
        return {"days": rt.cfg.deletion_days, "last_admin": await last_admin(db, account)}


@router.post("/me/deletion", status_code=202)
async def request_deletion(body: Confirm, rt: RT, user: User, response: Response):
    await throttle(rt, "deletion:" + str(user.id), 5, 300)
    due = await schedule(rt, user.id, user.session)
    clear(rt, response)
    return {"due_at": due}


@router.post("/auth/deletion/cancel", status_code=204)
async def cancel_deletion(body: Login, rt: RT, request: Request):
    await throttle(rt, "cancel:" + source(request), 10, 300)
    key, query = login_query(body)
    await throttle(rt, "cancel-login:" + digest(key), 5, 300)
    async with rt.db() as db:
        snapshot = await db.scalar(query)
    if not await verify_secret(snapshot, body.password.get_secret_value()) or not snapshot:
        raise unauthorized()
    async with rt.db.begin() as db:
        account = await db.get(Account, snapshot.id, with_for_update=True)
        if (
            not account
            or account.security_version != snapshot.security_version
            or account.password_hash != snapshot.password_hash
        ):
            raise unauthorized()
        await cancel_locked(db, account)
