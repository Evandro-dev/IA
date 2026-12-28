import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from fastapi import APIRouter, Request, Response
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError

from app.api.auth import clear
from app.api.registration import Destination, enabled
from app.auth import User, throttle
from app.core.dependencies import RT
from app.domain.contracts import Fault
from app.domain.identity import Strict, address
from app.infra.identity_models import Challenge, RecoveryEmail
from app.infra.models import Audit, Email, Session
from app.services.identity.challenges import grant, invalid
from app.services.identity.limits import allowed
from app.services.identity.sessions import digest, locked, require_recent
from app.services.mail_service import MailService

router = APIRouter(prefix="/me/email", tags=["account"])


class Change(Destination):
    proof_csrf: str | None = None


class Confirm(Strict):
    proof_csrf: str


def validate_intent(intent: Challenge | None, proof: Challenge, target: str, *, authorized: bool):
    if (
        not intent
        or intent.purpose != "email_change"
        or intent.account_id != proof.account_id
        or intent.security_version != proof.security_version
        or intent.revoked_at
        or intent.expires_at <= datetime.now(UTC)
        or intent.destination != target
        or (intent.consumed_at is not None) != authorized
    ):
        raise invalid()
    return intent


@router.post("/start", status_code=202)
async def start(rt: RT, user: User, request: Request, body: Change):
    enabled(rt)
    await throttle(rt, "email:" + str(user.id), 5, 3600)
    new = address(body.email)
    async with rt.db.begin() as db:
        a, s = await locked(db, rt.cfg, user.id, user.session)
        require_recent(s, "email")
        backup = await db.get(RecoveryEmail, a.id)
        if backup and backup.address.lower() == new.lower():
            raise Fault(422, "email", "O endereço alternativo precisa ser diferente.")
        previous = await db.get(Email, a.id, with_for_update=True)
        parent = None
        if previous:
            if not body.proof_csrf:
                if await allowed(rt, previous.comparison_key, "old"):
                    parent = uuid4()
                    db.add(
                        Challenge(
                            id=parent,
                            account_id=a.id,
                            security_version=a.security_version,
                            purpose="email_change",
                            address=new,
                            destination=new.lower(),
                            token_digest=digest(secrets.token_urlsafe(32)),
                            expires_at=datetime.now(UTC)
                            + timedelta(minutes=2 * rt.cfg.verification_minutes),
                        )
                    )
                    await MailService.enqueue(db, previous.address, "old", a, parent)
                return {"next": "old"}
            old = await grant(db, (request.cookies.get("ia_grant", ""), body.proof_csrf), "old")
            if (
                not old.parent_id
                or old.account_id != a.id
                or old.security_version != a.security_version
                or old.destination != previous.comparison_key
            ):
                raise invalid()
            parent = old.parent_id
            intent = validate_intent(
                await db.get(Challenge, parent, with_for_update=True),
                old,
                new.lower(),
                authorized=False,
            )
            intent.consumed_at = old.consumed_at = datetime.now(UTC)
            new = intent.address
        if await allowed(rt, new.lower(), "email") and not await db.scalar(
            select(Email.account_id).where(Email.comparison_key == new.lower())
        ):
            await MailService.enqueue(db, new, "email", a, parent)
    return {"next": "email"}


@router.post("/complete", status_code=204)
async def complete(rt: RT, user: User, request: Request, response: Response, body: Confirm):
    enabled(rt)
    try:
        async with rt.db.begin() as db:
            a, s = await locked(db, rt.cfg, user.id, user.session)
            require_recent(s, "email")
            previous = await db.get(Email, a.id, with_for_update=True)
            g = await grant(db, (request.cookies.get("ia_grant", ""), body.proof_csrf), "email")
            if g.account_id != a.id or g.security_version != a.security_version:
                raise invalid()
            now = datetime.now(UTC)
            g.consumed_at = now
            a.security_version += 1
            if previous:
                if not g.parent_id:
                    raise invalid()
                validate_intent(
                    await db.get(Challenge, g.parent_id, with_for_update=True),
                    g,
                    g.destination,
                    authorized=True,
                )
                await MailService.enqueue(db, previous.address, "email_changed", a)
                previous.address, previous.comparison_key, previous.verified_at = (
                    g.address,
                    g.destination,
                    now,
                )
            else:
                db.add(
                    Email(
                        account_id=a.id,
                        address=g.address,
                        comparison_key=g.destination,
                        verified_at=now,
                    )
                )
            await MailService.enqueue(db, g.address, "email_changed", a)
            backup = await db.get(RecoveryEmail, a.id)
            if backup:
                await MailService.enqueue(db, backup.address, "email_changed", a)
            db.add(Audit(owner=a.id, target=a.id, event="email.changed"))
            await db.execute(delete(Session).where(Session.owner == a.id))
    except IntegrityError:
        raise Fault(409, "email_conflict", "Não foi possível concluir a alteração.") from None
    clear(rt, response)
