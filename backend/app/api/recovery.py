from fastapi import APIRouter, Request
from pydantic import Field

from app.api.registration import GRANT, Destination, enabled
from app.auth import User, throttle
from app.core.dependencies import RT
from app.domain.identity import Strict
from app.infra.identity_models import RecoveryEmail
from app.services.identity.recovery import change_contact, request_contact

router = APIRouter(prefix="/me/recovery", tags=["account"])


class RecoveryProof(Strict):
    proof_csrf: str = Field(min_length=40, max_length=64)


@router.get("")
async def details(rt: RT, user: User):
    async with rt.db() as db:
        contact = await db.get(RecoveryEmail, user.id)
        return {"email": contact.address if contact else None}


@router.post("/start", status_code=202)
async def add(rt: RT, user: User, body: Destination):
    enabled(rt)
    await throttle(rt, "recovery:" + str(user.id), 5, 3600)
    await request_contact(rt, user.id, user.session, body.email)
    return {
        "message": "Abra o link enviado ao novo endereço nesta conta para confirmar a alteração."
    }


@router.post("/complete", status_code=204)
async def verify(rt: RT, user: User, body: RecoveryProof, request: Request):
    enabled(rt)
    await change_contact(
        rt, user.id, user.session, (request.cookies.get(GRANT, ""), body.proof_csrf)
    )


@router.delete("", status_code=204)
async def remove(rt: RT, user: User):
    enabled(rt)
    await change_contact(rt, user.id, user.session, None)
