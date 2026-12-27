from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, Request, Response
from pydantic import Field, SecretStr
from sqlalchemy import select

from app.api.auth import source
from app.auth import throttle
from app.domain.contracts import Fault
from app.domain.identity import NewPassword, Strict, address
from app.infra.models import Account, Email
from app.infra.oidc import configured
from app.infra.resources import RT, Runtime
from app.services.identity import enrollment
from app.services.identity.challenges import exchange, grant, queue
from app.services.identity.limits import allowed
from app.services.identity.registration import DOCUMENTS, VERSION, Registration, complete, reset

router = APIRouter(prefix="/auth", tags=["registration"])
GRANT = "ia_grant"
BROWSER = "ia_enrollment"
NOTICE = {"message": "Se o endereço for elegível, enviaremos um link. Abra-o neste navegador."}


class Destination(Strict):
    email: str = Field(max_length=254)


class Proof(Strict):
    purpose: Literal["invite", "register", "reset", "email", "old", "signup"]
    token: SecretStr = Field(min_length=40, max_length=64)


def proof(request: Request):
    return request.cookies.get(GRANT, ""), request.headers.get("x-csrf-token", "")


def enabled(rt: Runtime, registration=False):
    if rt.cfg.mail_backend == "disabled" or (registration and rt.cfg.signup_mode == "closed"):
        raise Fault(403, "closed", "Operação não disponível nesta instalação.")


@router.get("/options")
async def options(rt: RT):
    active = rt.cfg.mail_backend != "disabled"
    mode = rt.cfg.signup_mode
    return {
        "registration_mode": mode,
        "recovery_enabled": active,
        "providers": list(configured(rt.cfg)),
        "documents": DOCUMENTS if mode != "closed" else None,
        "version": VERSION,
    }


@router.post("/challenges/exchange")
async def consume(body: Proof, rt: RT, request: Request, response: Response):
    enabled(rt, body.purpose in ("invite", "register", "signup"))
    if (body.purpose in ("invite", "register") and rt.cfg.signup_mode != "invite") or (
        body.purpose == "signup" and rt.cfg.signup_mode != "public"
    ):
        raise Fault(403, "closed", "Cadastro indisponível.")
    await throttle(rt, "challenge:" + source(request), 20)
    async with rt.db.begin() as db:
        secret, csrf, end = await exchange(
            db,
            rt.cfg,
            body.token.get_secret_value(),
            body.purpose,
            request.cookies.get(BROWSER, ""),
        )
    response.set_cookie(
        GRANT,
        secret,
        path="/api/v1",
        httponly=True,
        secure=rt.cfg.work_mode == "production",
        samesite="strict",
        max_age=max(0, int((end - datetime.now(UTC)).total_seconds())),
    )
    return {"next": body.purpose, "csrf": csrf}


@router.post("/registration/start", status_code=202)
@router.post("/verification/resend", status_code=202)
async def start(
    body: Destination | enrollment.Application, rt: RT, request: Request, response: Response
):
    enabled(rt, True)
    await throttle(rt, "start:" + source(request), 10)
    if rt.cfg.signup_mode == "public":
        if request.url.path.endswith("/resend") and isinstance(body, Destination):
            await enrollment.resend(rt, request.cookies.get(BROWSER, ""), body.email)
        elif isinstance(body, enrollment.Application) and request.url.path.endswith("/start"):
            secret = await enrollment.begin(rt, body)
            if secret:
                response.set_cookie(
                    BROWSER,
                    secret,
                    path="/api/v1/auth",
                    max_age=rt.cfg.verification_minutes * 60,
                    httponly=True,
                    samesite="strict",
                    secure=rt.cfg.public_origin.startswith("https://"),
                )
        else:
            raise Fault(422, "application", "Confira os dados do cadastro.")
        return NOTICE
    target = address(body.email)
    async with rt.db.begin() as db:
        invite = await grant(db, proof(request), "invite")
        if (
            invite.destination == target.lower()
            and await allowed(rt, target.lower(), "register")
            and not await db.scalar(
                select(Email.account_id).where(Email.comparison_key == invite.destination)
            )
        ):
            queue(db, invite.address, "register", parent=invite.id)
    return {"message": "Se o convite corresponder ao endereço, enviaremos o link de confirmação."}


@router.post("/password/forgot", status_code=202)
async def forgot(body: Destination, rt: RT, request: Request):
    enabled(rt)
    await throttle(rt, "forgot:" + source(request), 10)
    target = address(body.email).lower()
    if await allowed(rt, target, "reset"):
        async with rt.db.begin() as db:
            row = (
                await db.execute(
                    select(Account, Email)
                    .join(Email)
                    .where(Email.comparison_key == target, Account.status == "active")
                )
            ).first()
            # Also write a short-lived cancelled row on a miss, without the supplied address.
            queue(db, row[1].address if row else "", "reset", row[0] if row else None)
    return {"message": "Se houver uma conta elegível, enviaremos instruções."}


@router.post("/registration/complete", status_code=201)
async def create(body: Registration | enrollment.Completion, rt: RT, request: Request):
    enabled(rt, True)
    await throttle(rt, "register:" + source(request), 10)
    if rt.cfg.signup_mode == "public" and isinstance(body, enrollment.Completion):
        await enrollment.confirm(
            rt, proof(request), request.cookies.get(BROWSER, ""), body.request_id
        )
    elif rt.cfg.signup_mode == "invite" and isinstance(body, Registration):
        await complete(rt, proof(request), body)
    else:
        raise Fault(422, "application", "Confira os dados do cadastro.")


@router.post("/password/reset", status_code=204)
async def new_password(body: NewPassword, rt: RT, request: Request):
    enabled(rt)
    await throttle(rt, "reset:" + source(request), 10)
    await reset(rt, proof(request), body)
