import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.domain.contracts import Fault
from app.infra.identity_models import Challenge, Outbox, PendingSignup, RecoveryEmail
from app.infra.models import Account, Email

from .sessions import digest


def invalid():
    return Fault(
        400, "invalid_proof", "Link inválido, vencido ou já utilizado. Solicite um novo link."
    )


def queue(
    db: AsyncSession,
    destination: str,
    purpose: str,
    account: Account | None = None,
    parent: UUID | None = None,
):
    db.add(
        Outbox(
            address=destination,
            purpose=purpose,
            state="cancelled" if purpose == "reset" and not account else "queued",
            parent_id=parent,
            account_id=account.id if account else None,
            security_version=account.security_version if account else None,
            expires_at=datetime.now(UTC) + timedelta(minutes=15),
        )
    )


async def notify(db: AsyncSession, a: Account):
    email = await db.get(Email, a.id)
    if email:
        queue(db, email.address, "changed", a)
    recovery = await db.get(RecoveryEmail, a.id)
    if recovery:
        queue(db, recovery.address, "changed", a)


async def lock_destination(db: AsyncSession, key: str, purpose: str):
    # Serialize exchange and delivery, including the creation of replacement grants.
    await db.execute(
        select(func.pg_advisory_xact_lock(func.hashtextextended(key + ":" + purpose, 0)))
    )


async def issue(db: AsyncSession, cfg: Settings, job: Outbox):
    key = job.address.lower()
    await lock_destination(db, key, job.purpose)
    now = datetime.now(UTC)
    if job.purpose == "reset" and not job.account_id:
        raise invalid()
    if job.account_id:
        a = await db.get(Account, job.account_id)
        if not a or a.security_version != job.security_version or a.status != "active":
            raise invalid()
        if job.purpose in ("reset", "old"):
            email = await db.get(Email, a.id)
            if not email:
                raise invalid()
            if email.address != job.address:
                backup = await db.get(RecoveryEmail, a.id)
                if job.purpose != "reset" or not backup or backup.address != job.address:
                    raise invalid()
    if job.purpose in ("changed", "recovery_email_added", "recovery_email_removed"):
        return None
    if job.purpose == "signup":
        pending = await db.get(PendingSignup, job.parent_id)
        if (
            not pending
            or pending.address != job.address
            or pending.expires_at <= now
            or cfg.signup_mode != "public"
        ):
            raise invalid()
    if job.purpose == "register":
        invitation = await db.get(Challenge, job.parent_id)
        if (
            not invitation
            or invitation.destination != key
            or invitation.purpose != "grant.invite"
            or invitation.revoked_at
            or invitation.consumed_at
            or invitation.expires_at <= now
        ):
            raise invalid()
    await db.execute(
        update(Challenge)
        .where(
            Challenge.destination == key,
            Challenge.account_id == job.account_id,
            Challenge.purpose.in_([job.purpose, "grant." + job.purpose]),
            Challenge.consumed_at.is_(None),
            Challenge.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )
    ttl = timedelta(minutes=cfg.verification_minutes)
    if job.purpose == "invite":
        ttl = timedelta(hours=cfg.invitation_hours)
    if job.purpose == "reset":
        ttl = timedelta(minutes=cfg.recovery_minutes)
    token = secrets.token_urlsafe(32)
    db.add(
        Challenge(
            purpose=job.purpose,
            destination=key,
            address=job.address,
            token_digest=digest(token),
            expires_at=now + ttl,
            account_id=job.account_id,
            security_version=job.security_version,
            parent_id=job.parent_id,
        )
    )
    return token


async def exchange(db: AsyncSession, cfg: Settings, token: str, purpose: str, browser: str = ""):
    key = await db.scalar(
        select(Challenge.destination).where(
            Challenge.purpose == purpose, Challenge.token_digest == digest(token)
        )
    )
    if key is None:
        raise invalid()
    await lock_destination(db, key, purpose)
    now = datetime.now(UTC)
    row = await db.scalar(
        update(Challenge)
        .where(
            Challenge.purpose == purpose,
            Challenge.token_digest == digest(token),
            Challenge.consumed_at.is_(None),
            Challenge.revoked_at.is_(None),
            Challenge.expires_at > func.clock_timestamp(),
        )
        .values(consumed_at=now)
        .returning(Challenge)
    )
    if not row:
        raise invalid()
    if purpose == "signup":
        pending = await db.get(PendingSignup, row.parent_id)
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
    ttl = (
        timedelta(minutes=cfg.grant_minutes)
        if purpose != "invite"
        else timedelta(minutes=cfg.verification_minutes + cfg.grant_minutes)
    )
    end = min(row.expires_at, now + ttl)
    db.add(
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
        )
    )
    return secret, csrf, end


async def grant(db: AsyncSession, proof: tuple[str, str], purpose: str, repeat: UUID | None = None):
    secret, csrf = proof
    row = await db.scalar(
        select(Challenge)
        .where(
            Challenge.purpose == "grant." + purpose,
            Challenge.token_digest == digest(secret),
            Challenge.csrf_digest == digest(csrf),
            Challenge.revoked_at.is_(None),
            Challenge.expires_at > func.clock_timestamp(),
        )
        .with_for_update()
    )
    if not row or (row.consumed_at and (not repeat or repeat != row.completion_key)):
        raise invalid()
    return row
