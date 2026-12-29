import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy.exc import IntegrityError

from app.core.principal import Principal
from app.core.rate_limit import throttle
from app.core.runtime import Runtime
from app.core.security import digest
from app.db.models import Challenge, Email
from app.db.repositories import accounts, challenges, sessions
from app.db.repositories.accounts import add_email
from app.db.repositories.audit import record
from app.db.repositories.challenges import add_challenge
from app.domain.exceptions import Fault
from app.domain.identity import address
from app.schemas.identity.email import Change, Confirm
from app.services.identity.challenges import grant, invalid
from app.services.identity.limits import allowed
from app.services.identity.sessions import locked, require_recent
from app.services.mail.service import MailService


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


async def start(rt: Runtime, user: Principal, grant_cookie: str, body: Change):
    await throttle(rt, "email:" + str(user.id), 5, 3600)
    new = address(body.email)
    async with rt.db.begin() as db:
        a, s = await locked(db, rt.cfg, user.id, user.session)
        require_recent(s, "email")
        backup = await accounts.recovery_email(db, a.id)
        if backup and backup.address.lower() == new.lower():
            raise Fault(422, "email", "O endereço alternativo precisa ser diferente.")
        previous = await accounts.email(db, a.id, lock=True)
        parent = None
        if previous:
            if not body.proof_csrf:
                if await allowed(rt, previous.comparison_key, "old"):
                    parent = uuid4()
                    add_challenge(
                        db,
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
                        ),
                    )
                    await MailService.enqueue(db, previous.address, "old", a, parent)
                return {"next": "old"}
            old = await grant(db, (grant_cookie, body.proof_csrf), "old")
            if (
                not old.parent_id
                or old.account_id != a.id
                or old.security_version != a.security_version
                or old.destination != previous.comparison_key
            ):
                raise invalid()
            parent = old.parent_id
            intent = validate_intent(
                await challenges.lock_intent(db, parent),
                old,
                new.lower(),
                authorized=False,
            )
            intent.consumed_at = old.consumed_at = datetime.now(UTC)
            new = intent.address
        if await allowed(rt, new.lower(), "email") and not await accounts.email_owner(
            db, new.lower()
        ):
            await MailService.enqueue(db, new, "email", a, parent)
    return {"next": "email"}


async def complete(rt: Runtime, user: Principal, grant_cookie: str, body: Confirm):
    try:
        async with rt.db.begin() as db:
            a, s = await locked(db, rt.cfg, user.id, user.session)
            require_recent(s, "email")
            previous = await accounts.email(db, a.id, lock=True)
            g = await grant(db, (grant_cookie, body.proof_csrf), "email")
            if g.account_id != a.id or g.security_version != a.security_version:
                raise invalid()
            now = datetime.now(UTC)
            g.consumed_at = now
            a.security_version += 1
            if previous:
                if not g.parent_id:
                    raise invalid()
                validate_intent(
                    await challenges.lock_intent(db, g.parent_id),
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
                add_email(
                    db,
                    Email(
                        account_id=a.id,
                        address=g.address,
                        comparison_key=g.destination,
                        verified_at=now,
                    ),
                )
            await MailService.enqueue(db, g.address, "email_changed", a)
            backup = await accounts.recovery_email(db, a.id)
            if backup:
                await MailService.enqueue(db, backup.address, "email_changed", a)
            record(db, owner=a.id, target=a.id, event="email.changed")
            await sessions.revoke_all(db, a.id)
    except IntegrityError:
        raise Fault(409, "email_conflict", "Não foi possível concluir a alteração.") from None
