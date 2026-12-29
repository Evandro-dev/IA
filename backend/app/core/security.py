import hashlib
import secrets

from app.domain.exceptions import Fault


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def check_csrf(expected: str, received: str):
    if not secrets.compare_digest(expected.encode(), received.encode()):
        raise Fault(403, "csrf", "Sessão inválida. Atualize a página.")
