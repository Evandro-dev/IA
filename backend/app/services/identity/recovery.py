"""Verified destinations for password resets. Never resolve a login by recovery email."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import delete, select

from app.core.runtime import Runtime
from app.db.models import Account, Audit, Email, RecoveryEmail, Session
from app.db.repositories import accounts
from app.domain.exceptions import Fault
from app.domain.identity import address
from app.services.mail_service import MailService

from .challenges import grant, invalid
from .limits import allowed
from .sessions import locked, require_recent


async def request_reset(rt: Runtime, email: str, alternate: bool):
    key = address(email).lower()
    if not await allowed(rt, key, "reset"):
        return
    async with rt.db.begin() as db:
        row = (
            await db.execute(
                select(Account, Email, RecoveryEmail)
                .join(Email, Email.account_id == Account.id)
                .outerjoin(RecoveryEmail, RecoveryEmail.account_id == Account.id)
                .where(Email.comparison_key == key, Account.status == "active")
            )
        ).first()
        target = (row[2] if alternate else row[1]) if row else None
        if not row or not target or not row[0].password_hash:
            await MailService.enqueue(db, "", "reset")
        elif not alternate or await allowed(rt, target.address.lower(), "alternate"):
            await MailService.enqueue(db, target.address, "reset", row[0])


async def request_contact(rt: Runtime, owner: UUID, sid: UUID, email: str):
    dest = address(email)
    async with rt.db.begin() as db:
        a, s = await locked(db, rt.cfg, owner, sid)
        require_recent(s, "recovery")
        primary = await accounts.email(db, owner)
        if not primary or primary.comparison_key == dest.lower():
            raise Fault(
                422,
                "recovery",
                "É necessário um e-mail principal verificado e um endereço diferente.",
            )
        if await allowed(rt, dest.lower(), "recovery"):
            await MailService.enqueue(db, dest, "recovery", a)
        s.reauth_until = None


async def change_contact(rt: Runtime, owner: UUID, sid: UUID, proof: tuple[str, str] | None):
    async with rt.db.begin() as db:
        a, s = await locked(db, rt.cfg, owner, sid)
        require_recent(s, "recovery")
        primary = await accounts.email(db, owner)
        if not primary:
            raise Fault(409, "recovery", "Mantenha um e-mail principal verificado.")
        old = await accounts.recovery_email(db, owner, lock=True)
        before = old.address if old else None
        now = datetime.now(UTC)
        if proof is not None:
            g = await grant(db, proof, "recovery")
            if (
                g.account_id != owner
                or g.security_version != a.security_version
                or g.destination == primary.comparison_key
            ):
                raise invalid()
            g.consumed_at = now
            if old:
                old.address, old.verified_at = g.address, now
            else:
                db.add(RecoveryEmail(account_id=owner, address=g.address, verified_at=now))
            action = "recovery_email_added"
        elif old:
            await db.delete(old)
            action = "recovery_email_removed"
        else:
            raise Fault(409, "recovery", "Nenhum endereço alternativo verificado.")
        a.security_version += 1
        s.security_version = a.security_version
        s.reauth_until = None
        await db.execute(delete(Session).where(Session.owner == owner, Session.id != sid))
        await MailService.enqueue(db, primary.address, action, a)
        if before:
            await MailService.enqueue(db, before, "recovery_email_removed", a)
        if proof is not None:
            await MailService.enqueue(db, g.address, action, a)
        db.add(Audit(owner=owner, target=owner, event=action))


async def details(rt: Runtime, owner: UUID):
    async with rt.db() as db:
        contact = await accounts.recovery_email(db, owner)
        return {"email": contact.address if contact else None}
