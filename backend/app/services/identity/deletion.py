"""Account suspension is reversible until the deadline. Purging is worker-only."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

import app.db.repositories.deletion as store
from app.core.runtime import Runtime
from app.db.models import Account, AccountDeletion
from app.db.repositories.audit import record
from app.db.repositories.deletion import add_account_deletion, remove_account_deletion
from app.domain.exceptions import Fault

from .challenges import notify
from .sessions import locked, require_recent, unauthorized


async def last_admin(db, account: Account):
    if not account.admin:
        return False
    return not await store.other_admin(db, account.id)


async def schedule(rt: Runtime, owner: UUID, sid: UUID):
    async with rt.db.begin() as db:
        # Serialize even when two different administrators confirm simultaneously.
        await store.serialize_admins(db)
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
        add_account_deletion(
            db, AccountDeletion(account_id=owner, state="pending", due_at=due, next_attempt=due)
        )
        account.status = "disabled"
        account.security_version += 1
        await store.suspend_activity(db, owner, now)
        record(db, owner=owner, target=owner, event="account.deletion.requested")
        await notify(db, account, "account_deletion_requested")
        return due


async def cancel_locked(db, account: Account):
    pending = await store.lock_request(db, account.id)
    if (
        account.status != "disabled"
        or not pending
        or pending.state != "pending"
        or pending.due_at <= datetime.now(UTC)
    ):
        raise unauthorized()
    await remove_account_deletion(db, pending)
    account.status = "active"
    account.security_version += 1
    record(db, owner=account.id, target=account.id, event="account.deletion.cancelled")
    await notify(db, account, "account_deletion_cancelled")
