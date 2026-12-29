from fastapi import APIRouter, Request

from app.core.auth import GRANT
from app.core.dependencies import RT, User
from app.core.rate_limit import throttle
from app.schemas.identity.recovery import RecoveryProof
from app.schemas.identity.registration import Destination
from app.services.identity.recovery import change_contact, request_contact
from app.services.identity.recovery import details as contact_details
from app.services.identity.registration import enabled

router = APIRouter(prefix="/me/recovery", tags=["account"])


@router.get("")
async def details(rt: RT, user: User):
    return await contact_details(rt, user.id)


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
