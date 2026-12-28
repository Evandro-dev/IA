from datetime import UTC, datetime, timedelta
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Response
from pydantic import Field, SecretStr, StrictBool, field_validator
from sqlalchemy import delete

from app.api.auth import cookie
from app.auth import User, throttle
from app.core.dependencies import RT
from app.core.runtime import Runtime
from app.domain.contracts import Fault, Identity
from app.domain.identity import NewPassword, ProfileInput, Strict
from app.infra.models import Account, Audit, Email, Profile, Session
from app.services.identity.challenges import notify
from app.services.identity.credentials import encode, matches
from app.services.identity.names import rename
from app.services.identity.sessions import (
    identity,
    locked,
    rotate,
    unauthorized,
)

router = APIRouter(tags=["account"])


class EditProfile(ProfileInput):
    version: int = Field(ge=0)


class Reauth(Strict):
    password: SecretStr = Field(min_length=1, max_length=256)
    purpose: Literal["sessions", "email", "identity", "username", "recovery", "deletion"]


class UsernameChange(Strict):
    username: str = Field(min_length=3, max_length=20)
    confirm: StrictBool

    @field_validator("confirm")
    @classmethod
    def confirmed(cls, value: bool):
        if not value:
            raise ValueError("Confirme a mudança do nome de usuário.")
        return value


@router.patch("/me/username")
async def update_username(rt: RT, user: User, body: UsernameChange) -> Identity:
    await throttle(rt, "username:" + str(user.id), 5, 300)
    return await rename(rt, user.id, user.session, body.username)


class ChangePassword(NewPassword):
    current: SecretStr = Field(min_length=1, max_length=256)


async def details(db, owner: UUID):
    account = await db.get(Account, owner)
    if not account:
        raise unauthorized()
    p = await db.get(Profile, owner)
    e = await db.get(Email, owner)
    return {
        "status": account.status,
        "full_name": p.full_name if p else "",
        "display_name": p.display_name if p else None,
        "version": p.version if p else 0,
        "locale": p.locale if p else "pt-BR",
        "email": e.address if e else None,
        "verified": bool(e),
    }


@router.get("/me")
async def me(rt: RT, user: User):
    async with rt.db() as db:
        return await details(db, user.id)


@router.patch("/me")
async def edit(rt: RT, user: User, body: EditProfile):
    async with rt.db.begin() as db:
        await locked(db, rt.cfg, user.id, user.session)
        p = await db.get(Profile, user.id, with_for_update=True)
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
            db.add(Profile(account_id=user.id, **fields))
        db.add(Audit(owner=user.id, target=user.id, event="profile.updated"))
        await db.flush()
        return await details(db, user.id)


async def check(rt: Runtime, owner: UUID, password: SecretStr):
    await throttle(rt, "reauth:" + str(owner), 5, 300)
    async with rt.db() as db:
        a = await db.get(Account, owner)
    if not await matches(a, password.get_secret_value()):
        raise Fault(403, "credentials", "Senha incorreta.")


@router.post("/auth/reauthenticate")
async def reauth(rt: RT, user: User, response: Response, body: Reauth) -> Identity:
    await check(rt, user.id, body.password)
    async with rt.db.begin() as db:
        a, s = await locked(db, rt.cfg, user.id, user.session)
        if s.csrf != user.identity.csrf:
            raise unauthorized()
        token = rotate(s)
        s.authenticated_at = datetime.now(UTC)
        s.reauth_purpose = body.purpose
        s.reauth_until = s.authenticated_at + timedelta(minutes=rt.cfg.reauth_minutes)
        db.add(Audit(owner=user.id, target=s.id, event="reauth." + body.purpose))
        view = await identity(db, a, s)
    cookie(rt, response, token, view)
    return view


@router.post("/me/password")
async def password(rt: RT, user: User, response: Response, body: ChangePassword) -> Identity:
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
        await db.execute(delete(Session).where(Session.owner == a.id, Session.id != s.id))
        token = rotate(s)
        db.add(Audit(owner=a.id, target=a.id, event="password.changed"))
        await notify(db, a, "password_changed")
        view = await identity(db, a, s)
    cookie(rt, response, token, view)
    return view
