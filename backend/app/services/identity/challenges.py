import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

import app.db.repositories.challenges as store
from app.core.config import Settings
from app.core.runtime import Runtime
from app.core.security import digest
from app.db.models import Account, Challenge, Outbox
from app.db.repositories import accounts
from app.db.repositories.challenges import add_challenge
from app.domain.exceptions import Fault
from app.domain.mail import ALIASES, LINKS, NOTICES
from app.services.mail.service import MailService


def invalid():
    return Fault(
        400, "invalid_proof", "Link inválido, vencido ou já utilizado. Solicite um novo link."
    )


async def notify(db: AsyncSession, a: Account, purpose: str = "changed"):
    email = await accounts.email(db, a.id)
    if email:
        await MailService.enqueue(db, email.address, purpose, a)
    recovery = await accounts.recovery_email(db, a.id)
    if recovery:
        await MailService.enqueue(db, recovery.address, purpose, a)


async def issue(db: AsyncSession, cfg: Settings, job: Outbox):
    if ALIASES.get(job.purpose, job.purpose) not in LINKS and job.purpose not in NOTICES:
        raise invalid()
    key = job.address.lower()
    await store.lock_destination(db, key, job.purpose)
    now = datetime.now(UTC)
    if job.purpose == "reset" and not job.account_id:
        raise invalid()
    if job.account_id:
        a = await accounts.get_account(db, job.account_id)
        if (
            not a
            or (a.status != "active" and job.purpose != "account_deletion_requested")
            or (
                job.purpose == "account_deletion_requested"
                and a.security_version != job.security_version
            )
            or (job.purpose not in NOTICES and a.security_version != job.security_version)
        ):
            raise invalid()
        if job.purpose in ("reset", "old"):
            email = await accounts.email(db, a.id)
            if not email:
                raise invalid()
            if email.address != job.address:
                backup = await accounts.recovery_email(db, a.id)
                if job.purpose != "reset" or not backup or backup.address != job.address:
                    raise invalid()
    if job.purpose in NOTICES:
        return None
    if job.purpose == "signup":
        pending = await store.pending(db, job.parent_id)
        if (
            not pending
            or pending.address != job.address
            or pending.expires_at <= now
            or cfg.signup_mode != "public"
        ):
            raise invalid()
    await store.invalidate_previous(db, job, key, now)
    ttl = timedelta(minutes=cfg.verification_minutes)
    if job.purpose == "reset":
        ttl = timedelta(minutes=cfg.recovery_minutes)
    token = secrets.token_urlsafe(32)
    add_challenge(
        db,
        Challenge(
            purpose=job.purpose,
            destination=key,
            address=job.address,
            token_digest=digest(token),
            expires_at=now + ttl,
            account_id=job.account_id,
            security_version=job.security_version,
            parent_id=job.parent_id,
        ),
    )
    return token


async def exchange(db: AsyncSession, cfg: Settings, token: str, purpose: str, browser: str = ""):
    key = await store.destination(db, purpose, digest(token))
    if key is None:
        raise invalid()
    await store.lock_destination(db, key, purpose)
    now = datetime.now(UTC)
    row = await store.consume(db, purpose, digest(token), now)
    if not row:
        raise invalid()
    if purpose == "signup":
        pending = await store.pending(db, row.parent_id)
        if (
            not pending
            or pending.expires_at <= now
            or not secrets.compare_digest(pending.browser_digest, digest(browser))
        ):
            raise Fault(
                400,
                "browser",
                "Abra o link no navegador em que iniciou o cadastro ou solicite outro cadastro.",
            )
    secret, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    ttl = timedelta(minutes=cfg.grant_minutes)
    end = min(row.expires_at, now + ttl)
    add_challenge(
        db,
        Challenge(
            purpose="grant." + purpose,
            address=row.address,
            destination=row.destination,
            account_id=row.account_id,
            security_version=row.security_version,
            token_digest=digest(secret),
            csrf_digest=digest(csrf),
            parent_id=row.parent_id,
            expires_at=end,
        ),
    )
    return secret, csrf, end


async def grant(db: AsyncSession, proof: tuple[str, str], purpose: str, repeat: UUID | None = None):
    secret, csrf = proof
    row = await store.lock_grant(db, purpose, digest(secret), digest(csrf))
    if not row or (row.consumed_at and (not repeat or repeat != row.completion_key)):
        raise invalid()
    return row


async def exchange_token(rt: Runtime, token: str, purpose: str, browser: str):
    async with rt.db.begin() as db:
        return await exchange(db, rt.cfg, token, purpose, browser)
