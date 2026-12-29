"""Authenticated synthetic events. There is deliberately no public webhook receiver."""

import hmac
from time import time
from typing import Literal
from uuid import UUID

from pydantic import Field, ValidationError

import app.db.repositories.mail_events as store
from app.core.runtime import Runtime
from app.schemas.identity.base import Strict
from app.services.mail.dispatch import circuit


class Event(Strict):
    provider: Literal["resend", "brevo"]
    event_id: str = Field(min_length=1, max_length=160)
    message_id: str = Field(min_length=1, max_length=256)
    intent: UUID
    state: Literal["delivered", "bounced", "complaint", "deferred"]


async def receive_simulated(rt: Runtime, raw: bytes, stamp: int, signature: bytes, secret: bytes):
    if rt.cfg.work_mode != "test" or rt.cfg.mail_backend != "test":
        raise ValueError("Eventos simulados indisponíveis.")
    if len(raw) > 4096 or len(secret) < 32 or abs(time() - stamp) > 300:
        return False
    expected = hmac.digest(secret, str(stamp).encode() + b"." + raw, "sha256")
    if not hmac.compare_digest(expected, signature):
        return False
    try:
        event = Event.model_validate_json(raw)
    except ValidationError:
        return False
    async with rt.db.begin() as db:
        job = await store.lock_message(db, event.intent)
        if (
            not job
            or job.provider != event.provider
            or job.state
            not in ("accepted", "uncertain", "delivered", "deferred", "bounced", "complaint")
        ):
            return False
        if job.external_id != event.message_id:
            if job.state != "uncertain" or job.external_id is not None:
                return False
            if await store.existing(db, event.message_id, event.provider):
                return False
        if not await store.insert_event(db, job.id, event.provider, event.event_id, event.state):
            return False
        job.external_id = event.message_id
        if job.state in ("accepted", "uncertain", "deferred") or event.state == "complaint":
            job.state = event.state
        return True


async def metrics(rt: Runtime):
    async with rt.db() as db:
        states, oldest, latency = await store.metrics(db)
    counts = {state: n for state, n in states}
    circuits = [p for p in ("resend", "brevo", "smtp", "test") if await rt.redis.exists(circuit(p))]
    return {
        "states": counts,
        "oldest_pending": oldest,
        "average_ms": float(latency) if latency is not None else None,
        "circuits": circuits,
        "alerts": [
            key
            for key in ("uncertain", "bounced", "complaint", "failed_permanent")
            if counts.get(key)
        ],
    }
