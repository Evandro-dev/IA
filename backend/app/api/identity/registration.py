from datetime import UTC, datetime

from fastapi import APIRouter, Request, Response

from app.core.auth import BROWSER, GRANT, bind_browser, proof, source
from app.core.dependencies import RT
from app.core.rate_limit import throttle
from app.schemas.identity.base import NewPassword
from app.schemas.identity.enrollment import Application, Completion
from app.schemas.identity.registration import Destination, Proof, RecoveryRequest
from app.services.identity import enrollment, recovery
from app.services.identity.challenges import exchange_token
from app.services.identity.limits import neutral_response
from app.services.identity.registration import enabled, reset
from app.services.identity.registration import options as access_options

router = APIRouter(prefix="/auth", tags=["registration"])
NOTICE = {"message": "Se o endereço for elegível, enviaremos um link. Abra-o neste navegador."}


@router.get("/options")
async def options(rt: RT):
    return access_options(rt)


@router.post("/challenges/exchange")
async def consume(body: Proof, rt: RT, request: Request, response: Response):
    enabled(rt, body.purpose == "signup")
    await throttle(rt, "challenge:" + source(request), 20)
    secret, csrf, end = await exchange_token(
        rt, body.token.get_secret_value(), body.purpose, request.cookies.get(BROWSER, "")
    )
    response.set_cookie(
        GRANT,
        secret,
        path="/api/v1",
        httponly=True,
        secure=rt.cfg.work_mode == "production" or rt.cfg.public_origin.startswith("https://"),
        samesite="strict",
        max_age=max(0, int((end - datetime.now(UTC)).total_seconds())),
    )
    return {"next": body.purpose, "csrf": csrf}


@router.post("/registration/start", status_code=202)
async def start(body: Application, rt: RT, request: Request, response: Response):
    enabled(rt, True)
    await throttle(rt, "start:" + source(request), 10)
    async with neutral_response("signup"):
        secret = await enrollment.begin(rt, body)
    if secret:
        bind_browser(rt, response, secret)
    return NOTICE


@router.post("/verification/resend", status_code=202)
async def resend(body: Destination, rt: RT, request: Request):
    enabled(rt, True)
    await throttle(rt, "start:" + source(request), 10)
    async with neutral_response("resend"):
        await enrollment.resend(rt, request.cookies.get(BROWSER, ""), body.email)
    return NOTICE


@router.post("/password/forgot", status_code=202)
async def forgot(body: RecoveryRequest, rt: RT, request: Request):
    enabled(rt)
    await throttle(rt, "forgot:" + source(request), 10)
    async with neutral_response("recovery"):
        await recovery.request_reset(rt, body.email, body.alternate)
    return {"message": "Se houver uma conta elegível, enviaremos instruções."}


@router.post("/registration/complete", status_code=201)
async def create(body: Completion, rt: RT, request: Request):
    enabled(rt, True)
    await throttle(rt, "register:" + source(request), 10)
    await enrollment.confirm(rt, proof(request), request.cookies.get(BROWSER, ""), body.request_id)


@router.post("/password/reset", status_code=204)
async def new_password(body: NewPassword, rt: RT, request: Request):
    enabled(rt)
    await throttle(rt, "reset:" + source(request), 10)
    await reset(rt, proof(request), body)
