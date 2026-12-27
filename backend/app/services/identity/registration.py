from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import delete, update
from sqlalchemy.exc import IntegrityError

from app.domain.contracts import Fault
from app.domain.identity import NewPassword, ProfileInput
from app.infra.identity_models import Acceptance, Challenge
from app.infra.models import Account, Audit, Email, Profile, Session
from app.infra.resources import Runtime
from app.services.mail_service import MailService

from .challenges import grant, invalid, notify
from .credentials import encode
from .sessions import digest

DOCUMENTS = {
    "terms": "Termos do teste local. Utilize apenas dados de teste e não compartilhe credenciais. Este ambiente é experimental e usa respostas simuladas.",
    "privacy": "Aviso do teste local. Nome, e-mail e histórico ficam na instalação para acesso ao piloto. O responsável local administra acesso, correção e remoção. Não utilize dados sensíveis.",
}
VERSION = digest("\n".join(DOCUMENTS.values()))


class Registration(ProfileInput, NewPassword):
    version: str
    accept_terms: bool
    read_privacy: bool
    request_id: UUID


async def complete(rt: Runtime, proof: tuple[str, str], body: Registration):
    if body.version != VERSION or not body.accept_terms or not body.read_privacy:
        raise Fault(422, "documents", "Confira a versão atual dos documentos.")
    async with rt.db() as db:
        await grant(db, proof, "register", body.request_id)
    encoded = await encode(body.password.get_secret_value(), body.confirmation.get_secret_value())
    now = datetime.now(UTC)
    try:
        async with rt.db.begin() as db:
            g = await grant(db, proof, "register", body.request_id)
            if g.consumed_at:
                return
            invite = await db.get(Challenge, g.parent_id, with_for_update=True)
            if (
                not invite
                or invite.purpose != "grant.invite"
                or invite.consumed_at
                or invite.revoked_at
                or invite.expires_at <= now
                or invite.destination != g.destination
            ):
                raise invalid()
            await create_account(db, "u_" + uuid4().hex, encoded, now, body, g)
            invite.consumed_at = g.consumed_at = now
            g.completion_key = body.request_id
    except IntegrityError:
        raise invalid() from None


async def reset(rt: Runtime, proof: tuple[str, str], body: NewPassword):
    async with rt.db() as db:
        target = (await grant(db, proof, "reset")).account_id
    encoded = await encode(body.password.get_secret_value(), body.confirmation.get_secret_value())
    async with rt.db.begin() as db:
        a = await db.get(Account, target, with_for_update=True)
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
    a = Account(
        username=username,
        password_hash=encoded,
        password_policy="nfc",
        password_changed_at=now if encoded else None,
    )
    db.add(a)
    await db.flush()
    db.add(Profile(account_id=a.id, **body.model_dump(include=set(ProfileInput.model_fields))))
    db.add(
        Email(
            account_id=a.id,
            address=g.address,
            comparison_key=g.destination,
            verified_at=now,
        )
    )
    db.add(Audit(owner=a.id, target=a.id, event="registered"))
    await MailService.enqueue(db, g.address, "welcome", a, intent=g.id)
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
