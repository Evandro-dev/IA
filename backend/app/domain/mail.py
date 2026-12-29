"""Versioned transactional content shared by SMTP and offline provider tests."""

from dataclasses import dataclass
from html import escape
from urllib.parse import urlsplit

VERSION = "1"
LINKS = {
    "verify_email": ("Confirme seu endereço", "Verifique seu e-mail para concluir o cadastro."),
    "password_reset": ("Redefina sua senha", "Escolha uma nova senha para sua conta."),
    "email_change_old": (
        "Autorize a mudança de e-mail",
        "Confirme que você solicitou a troca do endereço principal.",
    ),
    "email_change_new": (
        "Confirme seu novo endereço",
        "Confirme o novo endereço para a sua conta.",
    ),
    "recovery": (
        "Confirme seu endereço de recuperação",
        "Verifique o e-mail alternativo para recuperar sua senha.",
    ),
}
NOTICES = {
    "welcome": (
        "Boas-vindas à Orion",
        "Seu cadastro foi confirmado. Agora você pode entrar na sua conta.",
    ),
    "password_changed": (
        "Senha atualizada",
        "Sua senha foi alterada e as demais sessões foram encerradas.",
    ),
    "email_changed": ("E-mail atualizado", "Seu endereço principal foi alterado."),
    "recovery_email_added": (
        "Recuperação atualizada",
        "O e-mail alternativo de recuperação foi verificado.",
    ),
    "recovery_email_removed": (
        "Recuperação atualizada",
        "Este endereço foi removido da recuperação da conta.",
    ),
    "new_login": ("Novo acesso", "Uma nova sessão foi iniciada na Orion."),
    "identity_linked": (
        "Método de acesso adicionado",
        "Um provedor de login foi vinculado à conta.",
    ),
    "identity_unlinked": (
        "Método de acesso removido",
        "Um provedor de login foi desvinculado da conta.",
    ),
    "account_deletion_requested": (
        "Exclusão solicitada",
        "Recebemos uma solicitação de exclusão da conta. Para desfazer, selecione Cancelar exclusão na tela de entrada antes do prazo informado.",
    ),
    "account_deletion_cancelled": (
        "Exclusão cancelada",
        "Sua conta foi reativada. Entre para continuar.",
    ),
    "account_deletion_completed": (
        "Exclusão concluída",
        "O processamento da exclusão da conta foi concluído.",
    ),
    "changed": ("Alteração de segurança", "Uma configuração de segurança da conta foi alterada."),
}
ALIASES = {
    "signup": "verify_email",
    "reset": "password_reset",
    "old": "email_change_old",
    "email": "email_change_new",
}


@dataclass(frozen=True, repr=False)
class Message:
    subject: str
    text: str
    html: str


def render(origin: str, purpose: str, token: str | None):
    key = ALIASES.get(purpose, purpose)
    link = ""
    if key in LINKS:
        parts = urlsplit(origin)
        if (
            not token
            or parts.scheme not in ("http", "https")
            or not parts.hostname
            or parts.username
            or parts.password
            or parts.query
            or parts.fragment
            or parts.path not in ("", "/")
        ):
            raise ValueError("Link de verificação inválido")
        link = f"{origin.rstrip('/')}/verify#{purpose}/{token}"
        title, body = LINKS[key]
        footer = "Abra o link no navegador usado na solicitação. Não o compartilhe. Se não foi você, ignore esta mensagem."
    else:
        if key not in NOTICES or token is not None:
            raise ValueError("Modelo de e-mail inválido")
        title, body = NOTICES[key]
        footer = "Se não reconhece esta atividade, procure o responsável pela instalação."
    button = f'<p><a href="{escape(link, quote=True)}">{escape(title)}</a></p>' if link else ""
    html = (
        '<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1"></head>'
        '<body><main style="max-width:36rem;margin:auto;padding:20px;font:16px/1.5 sans-serif">'
        f"<strong>Orion AI</strong><h1>{escape(title)}</h1><p>{escape(body)}</p>{button}"
        f"<p>{escape(footer)}</p></main></body></html>"
    )
    return Message(
        "Orion · " + title, "\n\n".join(x for x in [title, body, link, footer] if x), html
    )
