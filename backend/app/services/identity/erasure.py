"""Resume one bounded deletion step at a time, independent of user sessions."""

import asyncio
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID

from openai import OpenAIError
from sqlalchemy import delete, func, select

from app.ai.files import delete_remote
from app.core.runtime import Runtime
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
from app.db.repositories.storage import lock
from app.domain.exceptions import Fault
from app.services.storage.objects import LOCAL, unlink_last

from .deletion import last_admin


def mark(root: Path | None, owner: UUID):
    # Independent of the database dump. No name, login or contact in this marker.
    if not root or root.is_symlink() or root.is_junction():
        raise OSError("Volume indisponível.")
    folder = root / ".retired"
    if folder.is_symlink() or folder.is_junction():
        raise OSError("Diretório inválido.")
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    marker = folder / owner.hex
    if marker.is_symlink():
        raise OSError("Marcador inválido.")
    marker.touch(mode=0o600, exist_ok=True)


async def remove_file(rt: Runtime, db, item: Resource):
    if not item.remote.startswith(LOCAL):
        shared = await db.scalar(
            select(Resource.id)
            .where(
                Resource.id != item.id, Resource.kind == item.kind, Resource.remote == item.remote
            )
            .limit(1)
        )
        if not shared:
            async with asyncio.timeout(30):
                await delete_remote(rt.ai, item)
    await unlink_last(db, rt.cfg, item)
    await db.delete(item)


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


async def advance(rt: Runtime, owner: UUID):
    async with rt.db.begin() as db:
        account = await accounts.get_account(db, owner, lock=True)
        row = await db.get(AccountDeletion, owner, with_for_update=True)
        now = datetime.now(UTC)
        if (
            not account
            or not row
            or row.state == "complete"
            or row.due_at > now
            or account.status != "disabled"
            or await last_admin(db, account)
        ):
            return False
        if row.state == "pending":
            row.state = "purging"
            row.next_attempt = now
            return True
        await lock(db)
        await asyncio.to_thread(mark, rt.cfg.objects_dir, owner)
        item = await db.scalar(
            select(Resource).where(Resource.owner == owner).limit(1).with_for_update()
        )
        if item:
            await remove_file(rt, db, item)
            row.next_attempt = now
        else:
            await remove_records(db, account)
            row.state = "complete"
            row.completed_at = now
        return True


async def erase_next(rt: Runtime):
    async with rt.db.begin() as db:
        entry = await db.scalar(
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
        if not entry:
            return False
        owner = entry.account_id
        entry.next_attempt = datetime.now(UTC) + timedelta(minutes=5)
    try:
        return await advance(rt, owner)
    except Fault, OSError, TimeoutError, OpenAIError, ValueError:
        # Retry after the lease. Never claim completion with outstanding provider work.
        return False
