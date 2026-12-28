import asyncio
import secrets
import unicodedata

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from starlette.concurrency import run_in_threadpool

from app.domain.contracts import Fault
from app.infra.models import Account

hasher = PasswordHasher()
DUMMY = hasher.hash(secrets.token_hex(32))
LIMIT = asyncio.Semaphore(3)

# Local baseline, independent of third-party password checking services.
BLOCKED = frozenset(
    {
        "password123456789",
        "senha1234567890",
        "qwertyuiopasdfghjkl",
        "correct horse battery staple",
        "12345678901234567890",
        "iloveyou123456789",
        "passwordpassword",
        "administrador123",
        "minhasenha123456",
        "senha123456789012345",
        "123456789abcdef",
        "abcdefghijklmnopqrstuvwxyz",
        "123456789qwerty",
        "qwerty123456789",
        "123456789qwertyuiop",
        "qwertyuiop1234567890",
        "password1234567",
        "password12345678",
        "password1234567890",
        "senha12345678901",
        "minhasenha12345",
        "minhasenha123456789",
        "qwertyuiopasdfgh",
        "iloveyouiloveyou",
        "letmeinletmeinletmein",
        "orionai123456789",
        "administrador123456",
        "welcome12345678",
        "changemechangeme",
        "qwertyuiopasdfghjklzxcvbnm",
    }
)


def validate(password: str, confirmation: str):
    normalized = unicodedata.normalize("NFC", password)
    if normalized != unicodedata.normalize("NFC", confirmation):
        raise Fault(422, "confirmation", "As senhas não coincidem.")
    if not 15 <= len(normalized) <= 256:
        raise Fault(422, "password_length", "Use de 15 a 256 caracteres.")
    key = normalized.strip().casefold()
    if (
        not key
        or key in BLOCKED
        or len(set(key)) == 1
        or key in "1234567890" * 26
        or key in "0123456789" * 26
    ):
        raise Fault(422, "common_password", "Esta senha é muito comum. Escolha outra.")
    return normalized


async def encode(password: str, confirmation: str):
    value = validate(password, confirmation)
    async with LIMIT:
        return await run_in_threadpool(hasher.hash, value)


def verify(encoded: str, password: str):
    try:
        return hasher.verify(encoded, password)
    except (InvalidHashError, VerificationError):
        return False


def for_policy(row: Account | None, value: str):
    return unicodedata.normalize("NFC", value) if row and row.password_policy == "nfc" else value


async def upgraded_hash(row: Account, value: str):
    """Only called after verification. Preserve the credential's input policy."""
    if not row.password_hash or not hasher.check_needs_rehash(row.password_hash):
        return None
    async with LIMIT:
        return await run_in_threadpool(hasher.hash, for_policy(row, value))


async def verify_secret(row: Account | None, value: str):
    value = for_policy(row, value)
    async with LIMIT:
        valid = await run_in_threadpool(
            verify, row.password_hash if row and row.password_hash else DUMMY, value
        )
    return bool(valid and row and row.password_hash)


async def matches(row: Account | None, value: str):
    return await verify_secret(row, value) and bool(row and row.status == "active")
