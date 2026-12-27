import time
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, func, select, update

from app.domain.contracts import Fault
from app.infra.identity_models import Attempt, Challenge, Outbox, PendingSignup
from app.infra.mail_simulation import Simulation
from app.infra.resources import Runtime
from app.services.identity.challenges import issue

from .mail_dispatch import circuit, dispatch
from .mail_templates import VERSION

WAITING = ("queued", "retry_scheduled")
STALE = timedelta(minutes=3)


async def sweep_mail(rt: Runtime):
    now = datetime.now(UTC)
    cutoff = now - timedelta(hours=24)
    async with rt.db.begin() as db:
        await db.execute(
            update(Outbox)
            .where(Outbox.state == "claimed", Outbox.claimed_at < now - STALE)
            .values(state="queued", claimed_at=None)
        )
        stale = await db.scalars(
            update(Outbox)
            .where(Outbox.state == "sending", Outbox.claimed_at < now - STALE)
            .values(state="uncertain", failure="worker_timeout")
            .returning(Outbox.id)
        )
        await db.execute(
            update(Attempt)
            .where(Attempt.outbox_id.in_(list(stale)), Attempt.state == "sending")
            .values(state="uncertain", error="worker_timeout")
        )
        await db.execute(
            update(Outbox)
            .where(Outbox.state.in_(WAITING), Outbox.expires_at <= now)
            .values(state="expired")
        )
        await db.execute(delete(PendingSignup).where(PendingSignup.expires_at <= now))
        await db.execute(
            delete(Outbox).where(
                Outbox.expires_at < cutoff,
                Outbox.state.in_(
                    ["accepted", "delivered", "expired", "cancelled", "failed_permanent"]
                ),
            )
        )
        await db.execute(delete(Challenge).where(Challenge.expires_at < cutoff))


async def reserve(rt: Runtime, provider: str):
    if await rt.redis.exists(circuit(provider)):
        return None
    async with rt.db.begin() as db:
        job = await db.scalar(
            select(Outbox)
            .where(
                Outbox.state.in_(WAITING),
                Outbox.available_at <= func.clock_timestamp(),
                (Outbox.provider.is_(None)) | (Outbox.provider == provider),
            )
            .order_by(Outbox.available_at, Outbox.created_at, Outbox.id)
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        if not job:
            return None
        job.provider = provider
        job.state = "claimed"
        job.claimed_at = datetime.now(UTC)
        return job.id, job.claimed_at


async def send_next(rt: Runtime, simulation: Simulation | None = None):
    if rt.cfg.mail_backend == "disabled":
        return False
    if simulation and (rt.cfg.work_mode != "test" or rt.cfg.mail_backend != "test"):
        raise ValueError("Transporte de teste desabilitado.")
    provider = simulation.provider if simulation else rt.cfg.mail_backend
    claim = await reserve(rt, provider)
    if not claim:
        return False
    key, stamp = claim
    async with rt.db.begin() as db:
        job = await db.scalar(
            select(Outbox)
            .where(Outbox.id == key, Outbox.state == "claimed", Outbox.claimed_at == stamp)
            .with_for_update()
        )
        if not job:
            return True
        if job.expires_at <= datetime.now(UTC):
            job.state = "expired"
            return True
        if job.template_version != VERSION:
            job.state = "failed_permanent"
            job.failure = "template_version"
            return True
        try:
            token = await issue(db, rt.cfg, job)
        except Fault:
            job.state = "cancelled"
            job.failure = "invalid_request"
            return True
        job.attempts += 1
        job.state = "sending"
        attempt = Attempt(outbox_id=key, provider=provider, ordinal=job.attempts, state="sending")
        db.add(attempt)
    started = time.monotonic()
    result = await dispatch(rt, job, token, simulation)
    latency = int((time.monotonic() - started) * 1000)
    state = result.state
    delay = max(result.retry_after, 2 ** min(job.attempts, 8))
    due = datetime.now(UTC) + timedelta(seconds=delay)
    if state == "retry_scheduled":
        if job.attempts >= 3:
            state = "failed_permanent"
        elif due >= job.expires_at:
            state = "expired"
        elif token and simulation and result.error != "connection":
            # An HTTP retry would require the exact same body, including the ephemeral secret.
            state = "uncertain"
    async with rt.db.begin() as db:
        updated = await db.scalar(
            update(Outbox)
            .where(Outbox.id == key, Outbox.state == "sending", Outbox.claimed_at == stamp)
            .values(
                state=state,
                failure=result.error,
                external_id=result.external_id,
                available_at=due if state == "retry_scheduled" else job.available_at,
            )
            .returning(Outbox.id)
        )
        if updated:
            await db.execute(
                update(Attempt)
                .where(Attempt.id == attempt.id)
                .values(state=state, error=result.error, latency_ms=latency)
            )
    if result.error == "credentials":
        await rt.redis.set(circuit(provider), "credentials", ex=300)
    return True
