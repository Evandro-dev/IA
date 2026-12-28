"""Account suspension is reversible until the deadline. Purging is worker-only."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import delete, select, text, update

from app.domain.contracts import Fault
from app.infra.identity_models import AccountDeletion, Challenge, Outbox
from app.infra.models import Account, Audit, Run, Session, Task
from app.infra.resources import Runtime

from .challenges import notify
from .sessions import locked, require_recent, unauthorized


async def last_admin(db, account: Account):
    if not account.admin:
        return False
    return not await db.scalar(
        select(Account.id)
        .where(Account.id != account.id, Account.admin.is_(True), Account.status == "active")
        .limit(1)
    )


async def schedule(rt: Runtime, owner: UUID, sid: UUID):
    async with rt.db.begin() as db:
        # Serialize even when two different administrators confirm simultaneously.
        await db.execute(text("SELECT pg_advisory_xact_lock(703822)"))
        account, session = await locked(db, rt.cfg, owner, sid)
        require_recent(session, "deletion")
        if await last_admin(db, account):
            raise Fault(
                409,
                "admin_required",
                "Mantenha outro administrador ativo antes de excluir sua conta.",
            )
        now = datetime.now(UTC)
        due = now + timedelta(days=rt.cfg.deletion_days)
        db.add(AccountDeletion(account_id=owner, state="pending", due_at=due, next_attempt=due))
        account.status = "disabled"
        account.security_version += 1
        await db.execute(delete(Session).where(Session.owner == owner))
        await db.execute(
            update(Challenge)
            .where(Challenge.account_id == owner, Challenge.consumed_at.is_(None))
            .values(revoked_at=now)
        )
        await db.execute(
            update(Outbox)
            .where(
                Outbox.account_id == owner,
                Outbox.state.in_(["queued", "retry_scheduled", "claimed"]),
            )
            .values(state="cancelled")
        )
        await db.execute(
            update(Task)
            .where(
                Task.owner == owner,
                Task.state.in_(["pending", "queued", "running"]),
                Task.kind != "cleanup",
            )
            .values(state="cancelled", lease=None)
        )
        await db.execute(
            update(Run)
            .where(Run.owner == owner, Run.status == "running")
            .values(status="interrupted", finished_at=now)
        )
        db.add(Audit(owner=owner, target=owner, event="account.deletion.requested"))
        await notify(db, account, "account_deletion_requested")
        return due


async def cancel_locked(db, account: Account):
    pending = await db.get(AccountDeletion, account.id, with_for_update=True)
    if (
        account.status != "disabled"
        or not pending
        or pending.state != "pending"
        or pending.due_at <= datetime.now(UTC)
    ):
        raise unauthorized()
    await db.delete(pending)
    account.status = "active"
    account.security_version += 1
    db.add(Audit(owner=account.id, target=account.id, event="account.deletion.cancelled"))
    await notify(db, account, "account_deletion_cancelled")
