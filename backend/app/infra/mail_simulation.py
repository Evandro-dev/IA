"""Provider contract fixtures. Never open a socket or load provider credentials."""

from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Literal

import httpx2 as http

from app.core.config import Settings
from app.infra.identity_models import Outbox
from app.services.mail_templates import render


@dataclass(frozen=True)
class Delivery:
    state: str
    error: str | None = None
    external_id: str | None = None
    retry_after: int = 0


def retry_delay(raw: str):
    if raw.isdecimal():
        return min(86400, int(raw[:10]))
    try:
        return max(0, int((parsedate_to_datetime(raw) - datetime.now(UTC)).total_seconds()) + 1)
    except TypeError, ValueError, OverflowError:
        return 0


@dataclass(frozen=True)
class Simulation:
    provider: Literal["resend", "brevo"]
    transport: http.MockTransport

    async def dispatch(self, cfg: Settings, job: Outbox, token: str | None):
        if (
            cfg.work_mode != "test"
            or cfg.mail_backend != "test"
            or not isinstance(self.transport, http.MockTransport)
        ):
            raise ValueError("Simulação de correio exclusiva de testes isolados.")
        msg = render(cfg.public_origin, job.purpose, token)
        headers = {}
        sender = "test@example.org"
        if self.provider == "resend":
            headers["Idempotency-Key"] = str(job.id)
            url = "https://resend.invalid/emails"
            body = {
                "from": sender,
                "to": [job.address],
                "subject": msg.subject,
                "text": msg.text,
                "html": msg.html,
            }
        else:
            url = "https://brevo.invalid/v3/smtp/email"
            body = {
                "sender": {"email": sender},
                "to": [{"email": job.address}],
                "subject": msg.subject,
                "textContent": msg.text,
                "htmlContent": msg.html,
            }
        async with http.AsyncClient(transport=self.transport, trust_env=False) as client:
            result = await client.post(url, json=body, headers=headers)
        if result.status_code == 429:
            return Delivery(
                "retry_scheduled",
                "quota",
                retry_after=retry_delay(result.headers.get("Retry-After", "")),
            )
        if result.status_code in (401, 403):
            return Delivery("failed_permanent", "credentials")
        if result.status_code in (400, 404, 422):
            return Delivery("failed_permanent", "rejected")
        if result.status_code in (200, 201, 202):
            data = result.json()
            key = (
                data.get("id" if self.provider == "resend" else "messageId")
                if isinstance(data, dict)
                else None
            )
            if isinstance(key, str) and 0 < len(key) <= 256:
                return Delivery("accepted", external_id=key)
        return Delivery("uncertain", "ambiguous")
