from datetime import UTC, datetime

from sqlalchemy import delete, update

from app.core.runtime import Runtime
from app.db.models import Acceptance, Account, Audit, Challenge, Email, Profile, Session
from app.db.repositories import accounts
from app.schemas.identity.base import NewPassword, ProfileInput
from app.services.mail_service import MailService

from .challenges import grant, invalid, notify
from .credentials import encode
from .sessions import digest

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
        await db.execute(delete(Session).where(Session.owner == a.id))
        await db.execute(
            update(Challenge)
            .where(Challenge.account_id == a.id, Challenge.consumed_at.is_(None))
            .values(revoked_at=g.consumed_at)
        )
        db.add(Audit(owner=a.id, target=a.id, event="password.reset"))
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
    db.add(a)
    await db.flush()
    db.add(Profile(account_id=a.id, **body.model_dump(include=set(ProfileInput.model_fields))))
    if target:
        db.add(
            Email(account_id=a.id, address=target, comparison_key=target.lower(), verified_at=now)
        )
    db.add(Audit(owner=a.id, target=a.id, event="registered"))
    for kind, document in DOCUMENTS.items():
        db.add(
            Acceptance(
                account_id=a.id,
                kind=kind,
                version=VERSION,
                document_digest=digest(document),
                action="accept" if kind == "terms" else "acknowledge",
            )
        )
    return a
