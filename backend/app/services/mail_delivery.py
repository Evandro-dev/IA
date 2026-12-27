import asyncio
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select, update

from app.domain.contracts import Fault
from app.infra import mail
from app.infra.identity_models import Challenge, Outbox, PendingSignup
from app.infra.resources import Runtime
from app.services.identity.challenges import issue


async def sweep_mail(rt: Runtime):
    now = datetime.now(UTC)
    cutoff = now - timedelta(hours=24)
    async with rt.db.begin() as db:
        await db.execute(
            update(Outbox)
            .where(Outbox.state == "sending", Outbox.claimed_at < now - timedelta(minutes=3))
            .values(state="uncertain", failure="worker_timeout")
        )
        await db.execute(delete(PendingSignup).where(PendingSignup.expires_at <= now))
        await db.execute(delete(Outbox).where(Outbox.expires_at < cutoff))
        await db.execute(delete(Challenge).where(Challenge.expires_at < cutoff))


async def send_next(rt: Runtime):
    if rt.cfg.mail_backend == "disabled":
        return False
    async with rt.db.begin() as db:
        job = await db.scalar(
            select(Outbox)
            .where(Outbox.state == "queued")
            .order_by(Outbox.created_at)
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        if not job:
            return False
        job.attempts += 1
        job.claimed_at = datetime.now(UTC)
        try:
            if job.expires_at <= job.claimed_at:
                job.state = "expired"
                return True
            token = await issue(db, rt.cfg, job)
        except Fault:
            job.state = "cancelled"
            job.failure = "invalid_request"
            return True
        job.state = "sending"
    try:
        await asyncio.to_thread(mail.deliver, rt.cfg, job.address, job.purpose, token)
        state = "accepted"
    except OSError, ValueError, RuntimeError, UnicodeError:
        state = "uncertain"
    async with rt.db.begin() as db:
        await db.execute(
            update(Outbox)
            .where(Outbox.id == job.id, Outbox.state == "sending")
            .values(state=state, failure="transport" if state == "uncertain" else None)
        )
    return True
