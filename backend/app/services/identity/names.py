import re
import secrets
import unicodedata
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy.exc import IntegrityError

from app.core.runtime import Runtime
from app.db.repositories.audit import record
from app.domain.exceptions import Fault

from .sessions import identity, locked, require_recent

RESERVED = frozenset(
    [
        "admin",
        "administrator",
        "administrador",
        "api",
        "auth",
        "account",
        "orion",
        "orionai",
        "suporte",
        "support",
        "system",
        "login",
        "register",
        "root",
        "security",
        "settings",
        "help",
        "mail",
        "contato",
    ]
)
COOLDOWN = timedelta(days=30)


def generated():
    return "orion_" + secrets.token_hex(10)


def social_username(name: str):
    clean = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    stem = re.sub("[^a-z0-9]+", ".", clean).strip(".")[:11].rstrip(".")
    return (stem or "orion") + "." + secrets.token_hex(4)


def normalize(value: str):
    if not value.isascii():
        raise Fault(422, "username", "Use apenas caracteres ASCII.")
    key = value.lower()
    if (
        not re.fullmatch(r"[a-z0-9][a-z0-9_.-]{1,18}[a-z0-9]", key)
        or key.startswith("u_")
        or key in RESERVED
    ):
        raise Fault(422, "username", "Nome de usuário inválido ou reservado.")
    return key


async def rename(rt: Runtime, owner: UUID, sid: UUID, value: str):
    key = normalize(value)
    try:
        async with rt.db.begin() as db:
            a, s = await locked(db, rt.cfg, owner, sid)
            require_recent(s, "username")
            now = datetime.now(UTC)
            if key == a.username.lower():
                raise Fault(422, "username", "Escolha um nome diferente.")
            if a.username_changed_at and now < a.username_changed_at + COOLDOWN:
                raise Fault(409, "cooldown", "Aguarde 30 dias entre alterações de nome de usuário.")
            a.username = key
            a.username_changed_at = now
            s.reauth_until = None
            record(db, owner=a.id, target=a.id, event="username.changed")
            await db.flush()
            return await identity(db, a, s)
    except IntegrityError:
        raise Fault(409, "username", "Nome de usuário indisponível.") from None
