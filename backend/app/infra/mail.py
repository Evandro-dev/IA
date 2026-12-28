"""Single network boundary. Never expose proof URLs in API responses or logs."""

import smtplib
import ssl
from email.message import EmailMessage

from app.core.config import Settings
from app.services.mail_templates import render


def deliver(cfg: Settings, address: str, purpose: str, token: str | None):
    if cfg.mail_backend != "smtp":
        raise RuntimeError("Correio não configurado")
    msg = EmailMessage()
    msg["From"] = cfg.smtp_from
    msg["To"] = address
    content = render(cfg.public_origin, purpose, token)
    msg["Subject"] = content.subject
    msg.set_content(content.text)
    msg.add_alternative(content.html, subtype="html")
    with smtplib.SMTP(cfg.smtp_host, cfg.smtp_port, timeout=10) as client:
        if cfg.smtp_starttls:
            client.starttls(context=ssl.create_default_context())
        if cfg.smtp_username and cfg.smtp_password:
            client.login(cfg.smtp_username, cfg.smtp_password.get_secret_value())
        client.send_message(msg)
