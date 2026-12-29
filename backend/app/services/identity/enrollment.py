"""A pending application never grants login or replaces a previous verified account."""

import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy.exc import IntegrityError

import app.db.repositories.registration as store
from app.core.runtime import Runtime
from app.core.security import digest
from app.db.models import ExternalIdentity, PendingSignup
from app.db.repositories import accounts
from app.db.repositories.identities import add_external_identity
from app.db.repositories.registration import add_pending_signup, remove_pending_signup
from app.domain.exceptions import Fault
from app.domain.identity import address
from app.schemas.identity.base import ProfileInput
from app.schemas.identity.enrollment import Application
from app.services.mail.service import MailService

from .challenges import grant, invalid
from .credentials import encode, validate
from .limits import allowed
from .names import generated
from .registration import VERSION, create_account


def check_documents(data: Application):
    if data.version != VERSION or not data.accept_terms or not data.read_privacy:
        raise Fault(422, "documents", "Confira e aceite os documentos do piloto local.")


async def begin(rt: Runtime, data: Application):
    check_documents(data)
    try:
        profile = ProfileInput(full_name=data.full_name)
    except ValueError:
        raise Fault(422, "name", "Informe um nome válido.") from None
    target = address(data.email)
    raw = data.password.get_secret_value()
    validate(raw, raw)
    secret = secrets.token_urlsafe(32)
    if not await allowed(rt, target.lower(), "signup"):
        return None
    encoded = await encode(raw, raw)
    async with rt.db.begin() as db:
        exists = await accounts.email_owner(db, target.lower())
        if not exists:
            pending = PendingSignup(
                id=uuid4(),
                address=target,
                full_name=profile.full_name,
                password_hash=encoded,
                browser_digest=digest(secret),
                version=VERSION,
                expires_at=datetime.now(UTC) + timedelta(minutes=rt.cfg.verification_minutes),
            )
            add_pending_signup(db, pending)
            await MailService.enqueue(db, target, "signup", parent=pending.id)
    return secret


async def resend(rt: Runtime, raw: str, email: str):
    target = address(email).lower()
    if not await allowed(rt, target, "signup"):
        return
    async with rt.db.begin() as db:
        pending = await store.lock_browser(db, digest(raw))
        if pending and pending.address.lower() == target and pending.version == VERSION:
            await MailService.enqueue(db, pending.address, "signup", parent=pending.id)


async def confirm(rt: Runtime, proof: tuple[str, str], browser: str, request_id: UUID):
    try:
        async with rt.db.begin() as db:
            g = await grant(db, proof, "signup", request_id)
            if g.consumed_at:
                return
            pending = await store.lock_pending(db, g.parent_id, digest(browser))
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
                add_external_identity(
                    db,
                    ExternalIdentity(
                        account_id=account.id,
                        provider=pending.provider,
                        issuer=pending.issuer,
                        subject=pending.subject,
                    ),
                )
            # Keep the enrollment's mail and challenges attributable after an email change.
            await store.bind_proofs(db, pending.id, account.id)
            g.consumed_at = now
            g.completion_key = request_id
            await remove_pending_signup(db, pending)
    except IntegrityError:
        raise invalid() from None
