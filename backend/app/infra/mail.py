"""Single network boundary. Never expose proof URLs in API responses or logs."""

import smtplib
import ssl
from email.message import EmailMessage

from app.config import Settings

TITLES = {
    "recovery": "Confirme seu endereço de recuperação",
    "recovery_email_added": "E-mail de recuperação verificado",
    "recovery_email_removed": "E-mail de recuperação removido",
    "signup": "Confirme seu cadastro Orion",
    "invite": "Convite para o piloto local",
    "register": "Confirme seu endereço",
    "reset": "Redefina sua senha",
    "email": "Confirme seu novo endereço",
    "old": "Autorize a mudança de e-mail",
    "changed": "Alteração de segurança na sua conta",
}


def deliver(cfg: Settings, address: str, purpose: str, token: str | None):
    if cfg.mail_backend != "smtp":
        raise RuntimeError("Correio não configurado")
    msg = EmailMessage()
    msg["From"] = cfg.smtp_from
    msg["To"] = address
    msg["Subject"] = "IA · " + TITLES[purpose]
    body = "Uma alteração de segurança foi realizada. Se não a reconhece, procure o responsável pela instalação."
    if token:
        link = f"{cfg.public_origin}/verify#{purpose}/{token}"
        body = f"Para continuar, abra o link e confirme a operação. Não compartilhe este link.\n\n{link}\n\nSe não foi você, ignore esta mensagem."
    msg.set_content(body)
    with smtplib.SMTP(cfg.smtp_host, cfg.smtp_port, timeout=10) as client:
        if cfg.smtp_starttls:
            client.starttls(context=ssl.create_default_context())
        if cfg.smtp_username and cfg.smtp_password:
            client.login(cfg.smtp_username, cfg.smtp_password.get_secret_value())
        client.send_message(msg)
