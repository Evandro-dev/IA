from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

import app.db.repositories.identities as store
from app.core.runtime import Runtime
from app.db.models import Account, ExternalIdentity
from app.db.repositories import accounts
from app.db.repositories.audit import record
from app.db.repositories.identities import add_external_identity, remove_external_identity
from app.domain.exceptions import Fault, missing
from app.domain.identity import address
from app.infra.oidc import Provider
from app.schemas.identity.base import ProfileInput

from .challenges import notify
from .names import social_username
from .registration import account_record
from .sessions import identity, issue, locked, require_recent, rotate, unauthorized


def conflict():
    return Fault(
        409,
        "method",
        "Não foi possível vincular este acesso. Entre pelo método original e confira Segurança e login.",
    )


async def attach(db: AsyncSession, a: Account, p: Provider, subject: str):
    # Both callers hold the account lock and have just verified the local identity.
    try:
        ext = ExternalIdentity(account_id=a.id, provider=p.name, issuer=p.issuer, subject=subject)
        add_external_identity(db, ext)
        await db.flush()
        record(db, owner=a.id, target=ext.id, event="identity.linked")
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
        ext = await store.lock_link(db, key, owner)
        if not ext:
            raise missing()
        remaining = await store.count_remaining(db, owner, key)
        if (not a.password_hash and not remaining) or s.method == ext.provider:
            raise conflict()
        s.reauth_until = None
        await store.revoke_provider(db, owner, ext.provider)
        record(db, owner=owner, target=key, event="identity.unlinked")
        await remove_external_identity(db, ext)
        await notify(db, a, "identity_unlinked")


async def login(rt: Runtime, p: Provider, subject: str, agent: str):
    async with rt.db.begin() as db:
        owner = await store.subject_owner(db, p.issuer, p.name, subject)
        if not owner:
            return None
        a = await accounts.get_account(db, owner, lock=True)
        ext = await store.lock_identity(db, p.issuer, p.name, subject)
        if not a or not ext or ext.account_id != a.id or a.status != "active":
            raise unauthorized()
        ext.last_used_at = datetime.now(UTC)
        return await issue(db, rt.cfg, a, agent, None, p.name)


async def register(
    rt: Runtime,
    p: Provider,
    subject: str,
    name: str | None,
    email: str | None,
    verified: bool,
    agent: str,
):
    """Account ownership is determined only by the validated issuer and subject."""
    try:
        profile = ProfileInput(full_name=name or "Usuário do Orion")
    except ValueError:
        profile = ProfileInput(full_name="Usuário do Orion")
    target = None
    if email and verified:
        try:
            target = address(email)
        except Fault:
            pass
    now = datetime.now(UTC)
    try:
        async with rt.db.begin() as db:
            if target and await accounts.email_owner(db, target.lower()):
                raise conflict()
            account = await account_record(
                db, social_username(profile.full_name), None, now, profile, target
            )
            add_external_identity(
                db,
                ExternalIdentity(
                    account_id=account.id,
                    provider=p.name,
                    issuer=p.issuer,
                    subject=subject,
                    last_used_at=now,
                ),
            )
            await db.flush()
            return await issue(db, rt.cfg, account, agent, None, p.name)
    except IntegrityError:
        raise conflict() from None


async def reauthenticate(
    rt: Runtime, owner: UUID, sid: UUID, p: Provider, subject: str, purpose: str, csrf: str
):
    async with rt.db.begin() as db:
        a, s = await locked(db, rt.cfg, owner, sid)
        ext = await store.lock_for_reauth(db, p.issuer, p.name, subject, owner)
        if not ext or s.csrf != csrf:
            raise unauthorized()
        token = rotate(s)
        s.authenticated_at = datetime.now(UTC)
        s.reauth_until = s.authenticated_at + timedelta(minutes=rt.cfg.reauth_minutes)
        s.reauth_purpose = purpose
        record(db, owner=owner, target=sid, event="reauth." + purpose)
        return await identity(db, a, s), token
