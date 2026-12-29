import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.db.models import Account, Audit, Session
from app.db.repositories import accounts
from app.db.repositories.sessions import lock_active
from app.domain.exceptions import Fault
from app.schemas.identity.auth import Identity
from app.services.mail_service import MailService


def digest(value: str):
    return hashlib.sha256(value.encode()).hexdigest()


def unauthorized():
    return Fault(401, "unauthorized", "Credenciais inválidas ou sessão expirada.")


async def locked(db: AsyncSession, cfg: Settings, owner: UUID, sid: UUID):
    row = await lock_active(db, cfg, owner, sid)
    if not row:
        raise unauthorized()
    return row[0], row[1]


async def identity(db: AsyncSession, a: Account, s: Session):
    profile = await accounts.profile(db, a.id)
    return Identity(
        id=a.id,
        username=a.username,
        admin=a.admin,
        csrf=s.csrf,
        expires_at=s.expires_at,
        method=s.method,
        has_password=bool(a.password_hash),
        display_name=(profile.display_name or profile.full_name) if profile else None,
    )


def client_label(agent: str):
    """Approximate display only. Never authorize by a User-Agent or retain the raw string."""
    agent = agent[:1024]
    browsers = (
        ("EdgiOS/", "Edge"),
        ("EdgA/", "Edge"),
        ("Edg/", "Edge"),
        ("OPR/", "Opera"),
        ("SamsungBrowser/", "Samsung Internet"),
        ("FxiOS/", "Firefox"),
        ("Firefox/", "Firefox"),
        ("CriOS/", "Chrome"),
        ("Chrome/", "Chrome"),
        ("Safari/", "Safari"),
    )
    systems = (
        ("iPad", "iPadOS"),
        ("iPhone", "iOS"),
        ("Android", "Android"),
        ("CrOS", "ChromeOS"),
        ("Windows", "Windows"),
        ("Macintosh", "macOS"),
        ("Linux", "Linux"),
    )
    browser = next((label for token, label in browsers if token in agent), "Outro navegador")
    system = next((label for token, label in systems if token in agent), None)
    return f"{browser} · {system}" if system else browser


def changed_client(stored: str | None, agent: str):
    """Ignore version upgrades, legacy labels, ambiguous clients and single-signal changes."""
    before = (stored or "").split(" · ")
    after = client_label(agent).split(" · ")
    return (
        len(before) == len(after) == 2
        and "Outro navegador" not in (before[0], after[0])
        and before[0] != after[0]
        and before[1] != after[1]
    )


def rotate(session: Session):
    token = secrets.token_urlsafe(48)
    session.digest = digest(token)
    session.csrf = secrets.token_urlsafe()
    session.reauth_purpose = None
    session.reauth_until = None
    return token


async def issue(
    db: AsyncSession,
    cfg: Settings,
    a: Account,
    agent: str,
    previous: str | None,
    method: str = "password",
):
    now = datetime.now(UTC)
    if previous:
        old = await db.scalar(
            select(Session)
            .where(Session.digest == digest(previous), Session.owner == a.id)
            .with_for_update()
        )
        if old:
            await db.delete(old)
    row = Session(
        owner=a.id,
        security_version=a.security_version,
        last_seen_at=now,
        method=method,
        client_label=client_label(agent),
        authenticated_at=now,
        expires_at=now + timedelta(hours=cfg.session_hours),
    )
    token = rotate(row)
    db.add(row)
    await db.flush()
    db.add(Audit(owner=a.id, target=row.id, event="login"))
    if cfg.mail_backend != "disabled":
        primary = await accounts.email(db, a.id)
        if primary:
            await MailService.enqueue(db, primary.address, "new_login", a, intent=row.id)
    return await identity(db, a, row), token


def require_recent(session: Session, purpose: str):
    if (
        session.reauth_purpose != purpose
        or not session.reauth_until
        or session.reauth_until <= datetime.now(UTC)
    ):
        raise Fault(403, "reauth", "Confirme sua identidade novamente.")
