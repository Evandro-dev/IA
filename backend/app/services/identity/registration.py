from datetime import UTC, datetime

import app.db.repositories.challenges as store
from app.core.runtime import Runtime
from app.core.security import digest
from app.db.models import Acceptance, Account, Challenge, Email, Profile
from app.db.repositories import accounts, sessions
from app.db.repositories.accounts import add_account, add_email, add_profile
from app.db.repositories.audit import record
from app.db.repositories.registration import add_acceptance
from app.domain.exceptions import Fault
from app.infra.oidc import configured
from app.schemas.identity.base import NewPassword, ProfileInput
from app.services.mail.service import MailService

from .challenges import grant, invalid, notify
from .credentials import encode

DOCUMENTS = {
    "terms": "Termos do teste local. Utilize apenas dados de teste e não compartilhe credenciais. Este ambiente é experimental e usa respostas simuladas.",
    "privacy": "Aviso do teste local. Nome, e-mail e histórico ficam na instalação para acesso ao piloto. O responsável local administra acesso, correção e remoção. Não utilize dados sensíveis.",
}
VERSION = digest("\n".join(DOCUMENTS.values()))


async def reset(rt: Runtime, proof: tuple[str, str], body: NewPassword):
    async with rt.db() as db:
        target = (await grant(db, proof, "reset")).account_id
    encoded = await encode(body.password.get_secret_value(), body.confirmation.get_secret_value())
    async with rt.db.begin() as db:
        a = await accounts.get_account(db, target, lock=True)
        g = await grant(db, proof, "reset")
        if (
            not a
            or not a.password_hash
            or a.status != "active"
            or a.security_version != g.security_version
        ):
            raise invalid()
        a.password_hash = encoded
        a.password_policy = "nfc"
        g.consumed_at = a.password_changed_at = datetime.now(UTC)
        a.security_version += 1
        await sessions.revoke_all(db, a.id)
        await store.revoke_for_reset(db, a.id, g.consumed_at)
        record(db, owner=a.id, target=a.id, event="password.reset")
        await notify(db, a, "password_changed")


async def create_account(
    db, username: str, encoded: str | None, now: datetime, body: ProfileInput, g: Challenge
):
    a = await account_record(db, username, encoded, now, body, g.address)
    await MailService.enqueue(db, g.address, "welcome", a, intent=g.id)
    return a


async def account_record(
    db, username: str, encoded: str | None, now: datetime, body: ProfileInput, target: str | None
):
    """Profile, verified contact (when available) and versioned consent in one transaction."""
    a = Account(
        username=username,
        password_hash=encoded,
        password_policy="nfc",
        password_changed_at=now if encoded else None,
    )
    add_account(db, a)
    await db.flush()
    add_profile(
        db, Profile(account_id=a.id, **body.model_dump(include=set(ProfileInput.model_fields)))
    )
    if target:
        add_email(
            db,
            Email(account_id=a.id, address=target, comparison_key=target.lower(), verified_at=now),
        )
    record(db, owner=a.id, target=a.id, event="registered")
    for kind, document in DOCUMENTS.items():
        add_acceptance(
            db,
            Acceptance(
                account_id=a.id,
                kind=kind,
                version=VERSION,
                document_digest=digest(document),
                action="accept" if kind == "terms" else "acknowledge",
            ),
        )
    return a


def enabled(rt: Runtime, registration=False):
    if rt.cfg.mail_backend == "disabled" or (registration and rt.cfg.signup_mode == "closed"):
        raise Fault(403, "closed", "Operação não disponível nesta instalação.")


def options(rt: Runtime):
    active = rt.cfg.mail_backend != "disabled"
    mode = rt.cfg.signup_mode
    return {
        "registration_mode": mode,
        "recovery_enabled": active,
        "providers": list(configured(rt.cfg)),
        "provider_setup": rt.cfg.work_mode == "development"
        and rt.cfg.public_origin
        in {"http://127.0.0.1:8000", "http://localhost:8000", "https://localhost:8443"},
        "documents": DOCUMENTS if mode != "closed" else None,
        "version": VERSION,
    }
