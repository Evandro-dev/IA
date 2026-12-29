from datetime import datetime
from uuid import UUID

from sqlalchemy import delete, func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    Acceptance,
    Account,
    AccountDeletion,
    Audit,
    Challenge,
    Conversation,
    Email,
    ExternalIdentity,
    Memory,
    Outbox,
    PendingSignup,
    Profile,
    Project,
    RecoveryEmail,
    Resource,
    Run,
    Session,
    Task,
)
from app.db.repositories import accounts


async def suspend_activity(db: AsyncSession, owner: UUID, now: datetime):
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


async def other_admin(db: AsyncSession, owner: UUID):
    return await db.scalar(
        select(Account.id)
        .where(Account.id != owner, Account.admin.is_(True), Account.status == "active")
        .limit(1)
    )


async def serialize_admins(db: AsyncSession):
    return await db.execute(text("SELECT pg_advisory_xact_lock(703822)"))


async def lock_request(db: AsyncSession, owner: UUID):
    return await db.get(AccountDeletion, owner, with_for_update=True)


async def remove_records(db, account: Account):
    owner = account.id
    primary = await accounts.email(db, owner)
    if primary:
        # Retire unfinished enrollments for the same address without touching other users.
        ids = select(PendingSignup.id).where(
            func.lower(PendingSignup.address) == primary.comparison_key
        )
        for model in (Challenge, Outbox):
            await db.execute(
                delete(model).where(
                    model.account_id.is_(None),
                    (model.parent_id.in_(ids))
                    | (
                        model.purpose.in_(["signup", "grant.signup", "reset"])
                        & (func.lower(model.address) == primary.comparison_key)
                    ),
                )
            )
        await db.execute(
            delete(PendingSignup).where(func.lower(PendingSignup.address) == primary.comparison_key)
        )
    for entity in (Session, Task, Memory, Run, Conversation, Project, Audit):
        await db.execute(delete(entity).where(entity.owner == owner))
    for model in (Acceptance, Challenge, ExternalIdentity, Outbox, RecoveryEmail, Email, Profile):
        await db.execute(delete(model).where(model.account_id == owner))
    await db.delete(account)


async def shared_remote(db: AsyncSession, item: Resource):
    return await db.scalar(
        select(Resource.id)
        .where(Resource.id != item.id, Resource.kind == item.kind, Resource.remote == item.remote)
        .limit(1)
    )


async def lock_next_file(db: AsyncSession, owner: UUID):
    return await db.scalar(
        select(Resource).where(Resource.owner == owner).limit(1).with_for_update()
    )


async def next_due(db: AsyncSession):
    return await db.scalar(
        select(AccountDeletion)
        .where(
            AccountDeletion.state != "complete",
            AccountDeletion.due_at <= func.now(),
            AccountDeletion.next_attempt <= func.now(),
        )
        .order_by(AccountDeletion.next_attempt)
        .limit(1)
        .with_for_update(skip_locked=True)
    )


def add_account_deletion(db: AsyncSession, row: AccountDeletion) -> None:
    db.add(row)


async def remove_account_deletion(db: AsyncSession, row: AccountDeletion) -> None:
    await db.delete(row)
