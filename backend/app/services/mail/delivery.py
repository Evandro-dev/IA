import time
from datetime import UTC, datetime, timedelta

import app.db.repositories.mail as store
from app.core.runtime import Runtime
from app.db.models import Attempt
from app.db.repositories.mail import add_attempt
from app.domain.exceptions import Fault
from app.domain.mail import VERSION
from app.infra.mail.simulation import Simulation
from app.services.identity.challenges import issue
from app.services.mail.dispatch import circuit, dispatch


async def sweep_mail(rt: Runtime):
    now = datetime.now(UTC)
    cutoff = now - timedelta(hours=24)
    async with rt.db.begin() as db:
        await store.sweep(db, now, cutoff)


async def reserve(rt: Runtime, provider: str):
    if await rt.redis.exists(circuit(provider)):
        return None
    async with rt.db.begin() as db:
        job = await store.lock_next(db, provider)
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
        job = await store.lock_claim(db, key, stamp)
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
        add_attempt(db, attempt)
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
        updated = await store.finish(
            db, key, stamp, state, result.error, result.external_id, due, job.available_at
        )
        if updated:
            await store.finish_attempt(db, attempt.id, state, result.error, latency)
    if result.error == "credentials":
        await rt.redis.set(circuit(provider), "credentials", ex=300)
    return True
