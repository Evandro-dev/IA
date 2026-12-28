from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.contracts import Fault, missing
from app.domain.identity import ProfileInput, address
from app.infra.identity_models import Acceptance, ExternalIdentity
from app.infra.models import Account, Audit, Email, Profile, Session
from app.infra.oidc import Provider
from app.infra.resources import Runtime

from .challenges import notify
from .names import generated
from .registration import DOCUMENTS, VERSION
from .sessions import digest, identity, issue, locked, require_recent, rotate, unauthorized


def conflict():
    return Fault(409, "method", "Método de acesso indisponível. Confira os vínculos da conta.")


async def attach(db: AsyncSession, a: Account, p: Provider, subject: str):
    # Both callers hold the account lock and have just verified the local identity.
    try:
        ext = ExternalIdentity(
            account_id=a.id, provider=p.name, issuer=p.issuer, subject=subject
        )
        db.add(ext)
        await db.flush()
        db.add(Audit(owner=a.id, target=ext.id, event="identity.linked"))
        await notify(db, a, "identity_linked")
    except IntegrityError:
        raise conflict() from None


async def link(rt: Runtime, owner: UUID, sid: UUID, p: Provider, subject: str):
    async with rt.db.begin() as db:
        a, s = await locked(db, rt.cfg, owner, sid)
        require_recent(s, "identity")
        s.reauth_until = None
        await attach(db, a, p, subject)


async def unlink(rt: Runtime, owner: UUID, sid: UUID, key: UUID):
    async with rt.db.begin() as db:
        a, s = await locked(db, rt.cfg, owner, sid)
        require_recent(s, "identity")
        ext = await db.scalar(
            select(ExternalIdentity)
            .where(ExternalIdentity.id == key, ExternalIdentity.account_id == owner)
            .with_for_update()
        )
        if not ext:
            raise missing()
        remaining = await db.scalar(
            select(func.count())
            .select_from(ExternalIdentity)
            .where(ExternalIdentity.account_id == owner, ExternalIdentity.id != key)
        )
        if (not a.password_hash and not remaining) or s.method == ext.provider:
            raise conflict()
        s.reauth_until = None
        await db.execute(
            delete(Session).where(Session.owner == owner, Session.method == ext.provider)
        )
        db.add(Audit(owner=owner, target=key, event="identity.unlinked"))
        await db.delete(ext)
        await notify(db, a, "identity_unlinked")


async def login(rt: Runtime, p: Provider, subject: str, agent: str):
    async with rt.db.begin() as db:
        query = select(ExternalIdentity).where(
            ExternalIdentity.issuer == p.issuer,
            ExternalIdentity.subject == subject,
            ExternalIdentity.provider == p.name,
        )
        owner = await db.scalar(query.with_only_columns(ExternalIdentity.account_id))
        if not owner:
            return None
        a = await db.get(Account, owner, with_for_update=True)
        ext = await db.scalar(query.with_for_update())
        if not a or not ext or ext.account_id != a.id or a.status != "active":
            raise unauthorized()
        ext.last_used_at = datetime.now(UTC)
        return await issue(db, rt.cfg, a, agent, None, p.name)


async def register(
    rt: Runtime,
    p: Provider,
    subject: str,
    full_name: str,
    email_value: str,
    accept_terms: bool,
    read_privacy: bool,
    version: str,
    agent: str,
):
    """Create a first social account only from a verified provider email and explicit consent."""
    if version != VERSION or not accept_terms or not read_privacy:
        raise Fault(422, "documents", "Confira e aceite os documentos do piloto local.")
    try:
        profile = ProfileInput(full_name=full_name)
        target = address(email_value)
    except (ValueError, Fault):
        raise Fault(422, "profile", "Confira seu nome e e-mail.") from None
    now = datetime.now(UTC)
    try:
        async with rt.db.begin() as db:
            exists = await db.scalar(
                select(Email.account_id).where(Email.comparison_key == target.lower())
            )
            if exists:
                raise Fault(
                    409,
                    "existing_account",
                    "Já existe uma conta com este e-mail. Entre nela primeiro e vincule o provedor nas configurações de segurança.",
                )
            account = Account(
                username=generated(),
                password_hash=None,
                password_policy="nfc",
                password_changed_at=None,
            )
            db.add(account)
            await db.flush()
            db.add(
                Profile(
                    account_id=account.id,
                    **profile.model_dump(include=set(ProfileInput.model_fields)),
                )
            )
            db.add(
                Email(
                    account_id=account.id,
                    address=target,
                    comparison_key=target.lower(),
                    verified_at=now,
                )
            )
            external = ExternalIdentity(
                account_id=account.id,
                provider=p.name,
                issuer=p.issuer,
                subject=subject,
            )
            db.add(external)
            db.add(Audit(owner=account.id, target=account.id, event="registered"))
            for kind, document in DOCUMENTS.items():
                db.add(
                    Acceptance(
                        account_id=account.id,
                        kind=kind,
                        version=VERSION,
                        document_digest=digest(document),
                        action="accept" if kind == "terms" else "acknowledge",
                    )
                )
            await db.flush()
            view, token = await issue(db, rt.cfg, account, agent, None, p.name)
            return view, token
    except IntegrityError:
        raise Fault(
            409,
            "existing_account",
            "Esta identidade ou este e-mail já está associado a uma conta. Entre na conta existente para vincular o provedor.",
        ) from None


async def reauthenticate(
    rt: Runtime, owner: UUID, sid: UUID, p: Provider, subject: str, purpose: str = "identity"
):
    async with rt.db.begin() as db:
        a, s = await locked(db, rt.cfg, owner, sid)
        ext = await db.scalar(
            select(ExternalIdentity)
            .where(
                ExternalIdentity.issuer == p.issuer,
                ExternalIdentity.subject == subject,
                ExternalIdentity.provider == p.name,
                ExternalIdentity.account_id == owner,
            )
            .with_for_update()
        )
        if not ext:
            raise unauthorized()
        token = rotate(s)
        s.authenticated_at = datetime.now(UTC)
        s.reauth_until = s.authenticated_at + timedelta(minutes=rt.cfg.reauth_minutes)
        s.reauth_purpose = purpose
        db.add(Audit(owner=owner, target=sid, event="reauth." + purpose))
        return await identity(db, a, s), token
