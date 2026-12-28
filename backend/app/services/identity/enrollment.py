"""A pending application never grants login or replaces a previous verified account."""

import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from pydantic import Field, SecretStr, StrictBool
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError

from app.domain.contracts import Fault
from app.domain.identity import ProfileInput, Strict, address
from app.infra.identity_models import Challenge, ExternalIdentity, Outbox, PendingSignup
from app.infra.models import Email
from app.infra.resources import Runtime
from app.services.mail_service import MailService

from .challenges import grant, invalid
from .credentials import encode, validate
from .limits import allowed
from .names import generated
from .registration import VERSION, create_account
from .sessions import digest


class SocialApplication(Strict):
    full_name: str = Field(min_length=1, max_length=120)
    email: str = Field(max_length=254)
    accept_terms: StrictBool
    read_privacy: StrictBool
    version: str = Field(max_length=128)


class Application(SocialApplication):
    password: SecretStr = Field(min_length=1, max_length=256)


class Completion(Strict):
    request_id: UUID


def check_documents(data: SocialApplication):
    if data.version != VERSION or not data.accept_terms or not data.read_privacy:
        raise Fault(422, "documents", "Confira e aceite os documentos do piloto local.")


async def begin(rt: Runtime, data: SocialApplication, external: tuple[str, str, str] | None = None):
    if (external is None) != isinstance(data, Application):
        raise invalid()
    check_documents(data)
    try:
        profile = ProfileInput(full_name=data.full_name)
    except ValueError:
        raise Fault(422, "name", "Informe um nome válido.") from None
    target = address(data.email)
    raw = data.password.get_secret_value() if isinstance(data, Application) else None
    if raw is not None:
        validate(raw, raw)
    secret = secrets.token_urlsafe(32)
    if not await allowed(rt, target.lower(), "signup"):
        return None
    encoded = await encode(raw, raw) if raw is not None else None
    async with rt.db.begin() as db:
        exists = await db.scalar(
            select(Email.account_id).where(Email.comparison_key == target.lower())
        )
        if not exists:
            pending = PendingSignup(
                id=uuid4(),
                address=target,
                full_name=profile.full_name,
                password_hash=encoded,
                provider=external[0] if external else None,
                issuer=external[1] if external else None,
                subject=external[2] if external else None,
                browser_digest=digest(secret),
                version=VERSION,
                expires_at=datetime.now(UTC) + timedelta(minutes=rt.cfg.verification_minutes),
            )
            db.add(pending)
            await MailService.enqueue(db, target, "signup", parent=pending.id)
    return secret


async def resend(rt: Runtime, raw: str, email: str):
    target = address(email).lower()
    if not await allowed(rt, target, "signup"):
        return
    async with rt.db.begin() as db:
        pending = await db.scalar(
            select(PendingSignup)
            .where(
                PendingSignup.browser_digest == digest(raw),
                PendingSignup.expires_at > func.clock_timestamp(),
            )
            .with_for_update()
        )
        if pending and pending.address.lower() == target and pending.version == VERSION:
            await MailService.enqueue(db, pending.address, "signup", parent=pending.id)


async def confirm(rt: Runtime, proof: tuple[str, str], browser: str, request_id: UUID):
    try:
        async with rt.db.begin() as db:
            g = await grant(db, proof, "signup", request_id)
            if g.consumed_at:
                return
            pending = await db.scalar(
                select(PendingSignup)
                .where(
                    PendingSignup.id == g.parent_id,
                    PendingSignup.browser_digest == digest(browser),
                    PendingSignup.expires_at > func.clock_timestamp(),
                )
                .with_for_update()
            )
            if not pending or pending.version != VERSION or pending.address != g.address:
                raise invalid()
            now = datetime.now(UTC)
            if pending.provider and rt.cfg.work_mode != "test":
                from app.infra.oidc import configured

                bound = configured(rt.cfg).get(pending.provider)
                if not bound or bound.issuer != pending.issuer:
                    raise invalid()
            account = await create_account(
                db,
                generated(),
                pending.password_hash,
                now,
                ProfileInput(full_name=pending.full_name),
                g,
            )
            if pending.provider:
                db.add(
                    ExternalIdentity(
                        account_id=account.id,
                        provider=pending.provider,
                        issuer=pending.issuer,
                        subject=pending.subject,
                    )
                )
            # Keep the enrollment's mail and challenges attributable after an email change.
            for record in (Challenge, Outbox):
                await db.execute(
                    update(record)
                    .where(record.parent_id == pending.id, record.account_id.is_(None))
                    .values(account_id=account.id)
                )
            g.consumed_at = now
            g.completion_key = request_id
            await db.delete(pending)
    except IntegrityError:
        raise invalid() from None
