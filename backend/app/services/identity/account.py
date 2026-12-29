from datetime import UTC, datetime, timedelta
from uuid import UUID

from pydantic import SecretStr

from app.core.principal import Principal
from app.core.rate_limit import throttle
from app.core.runtime import Runtime
from app.db.models import Profile
from app.db.repositories import accounts, sessions
from app.db.repositories.accounts import add_profile
from app.db.repositories.audit import record
from app.domain.exceptions import Fault
from app.schemas.identity.account import ChangePassword, EditProfile, Reauth
from app.schemas.identity.auth import Identity
from app.services.identity.challenges import notify
from app.services.identity.credentials import encode, matches
from app.services.identity.sessions import identity, locked, rotate, unauthorized


async def details(db, owner: UUID):
    account = await accounts.get_account(db, owner)
    if not account:
        raise unauthorized()
    p = await accounts.profile(db, owner)
    e = await accounts.email(db, owner)
    return {
        "status": account.status,
        "full_name": p.full_name if p else "",
        "display_name": p.display_name if p else None,
        "version": p.version if p else 0,
        "locale": p.locale if p else "pt-BR",
        "email": e.address if e else None,
        "verified": bool(e),
    }


async def check(rt: Runtime, owner: UUID, password: SecretStr):
    await throttle(rt, "reauth:" + str(owner), 5, 300)
    async with rt.db() as db:
        a = await accounts.get_account(db, owner)
    if not await matches(a, password.get_secret_value()):
        raise Fault(403, "credentials", "Senha incorreta.")


async def me(rt: Runtime, user: Principal):
    async with rt.db() as db:
        return await details(db, user.id)


async def edit(rt: Runtime, user: Principal, body: EditProfile):
    async with rt.db.begin() as db:
        await locked(db, rt.cfg, user.id, user.session)
        p = await accounts.profile(db, user.id, lock=True)
        if body.version != (p.version if p else 0):
            raise Fault(
                409, "version", "Perfil atualizado em outra aba. Recarregue antes de salvar."
            )
        fields = body.model_dump(exclude={"version"}, exclude_unset=True)
        if p:
            for name, value in fields.items():
                setattr(p, name, value)
            p.version += 1
        else:
            add_profile(db, Profile(account_id=user.id, **fields))
        record(db, owner=user.id, target=user.id, event="profile.updated")
        await db.flush()
        return await details(db, user.id)


async def reauth(rt: Runtime, user: Principal, body: Reauth) -> tuple[Identity, str]:
    await check(rt, user.id, body.password)
    async with rt.db.begin() as db:
        a, s = await locked(db, rt.cfg, user.id, user.session)
        if s.csrf != user.identity.csrf:
            raise unauthorized()
        token = rotate(s)
        s.authenticated_at = datetime.now(UTC)
        s.reauth_purpose = body.purpose
        s.reauth_until = s.authenticated_at + timedelta(minutes=rt.cfg.reauth_minutes)
        record(db, owner=user.id, target=s.id, event="reauth." + body.purpose)
        view = await identity(db, a, s)
    return view, token


async def password(rt: Runtime, user: Principal, body: ChangePassword) -> tuple[Identity, str]:
    await check(rt, user.id, body.current)
    encoded = await encode(body.password.get_secret_value(), body.confirmation.get_secret_value())
    async with rt.db.begin() as db:
        a, s = await locked(db, rt.cfg, user.id, user.session)
        if s.csrf != user.identity.csrf:
            raise unauthorized()
        a.password_policy = "nfc"
        a.password_hash = encoded
        a.security_version += 1
        s.security_version = a.security_version
        s.authenticated_at = a.password_changed_at = datetime.now(UTC)
        await sessions.revoke_all(db, a.id, s.id)
        token = rotate(s)
        record(db, owner=a.id, target=a.id, event="password.changed")
        await notify(db, a, "password_changed")
        view = await identity(db, a, s)
    return view, token
