"""Transport outcome policy. No cross-provider retries on ambiguous results."""

import asyncio
import smtplib

import httpx2 as http

from app.infra import mail
from app.infra.identity_models import Outbox
from app.infra.mail_simulation import Delivery, Simulation
from app.infra.resources import Runtime


def circuit(provider: str):
    return "ia:v1:mail:circuit:" + provider


async def dispatch(rt: Runtime, job: Outbox, token: str | None, simulation: Simulation | None):
    try:
        if simulation:
            return await simulation.dispatch(rt.cfg, job, token)
        await asyncio.to_thread(mail.deliver, rt.cfg, job.address, job.purpose, token)
        return Delivery("accepted")
    except smtplib.SMTPAuthenticationError:
        return Delivery("failed_permanent", "credentials")
    except smtplib.SMTPRecipientsRefused:
        return Delivery("failed_permanent", "recipient")
    except smtplib.SMTPResponseException as exc:
        if 400 <= exc.smtp_code < 500:
            return Delivery("retry_scheduled", "temporary")
        return Delivery("failed_permanent", "rejected")
    except (ConnectionRefusedError, http.ConnectError):
        return Delivery("retry_scheduled", "connection")
    except (http.HTTPError, OSError, ValueError, RuntimeError, UnicodeError):
        return Delivery("uncertain", "transport")
