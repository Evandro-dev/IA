"""Resume one bounded deletion step at a time, independent of user sessions."""

import asyncio
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID

from openai import OpenAIError

import app.db.repositories.deletion as store
from app.ai.files import delete_remote
from app.core.runtime import Runtime
from app.db.models import (
    Resource,
)
from app.db.repositories import accounts
from app.db.repositories.resources import remove_resource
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
        shared = await store.shared_remote(db, item)
        if not shared:
            async with asyncio.timeout(30):
                await delete_remote(rt.ai, item)
    await unlink_last(db, rt.cfg, item)
    await remove_resource(db, item)


async def advance(rt: Runtime, owner: UUID):
    async with rt.db.begin() as db:
        account = await accounts.get_account(db, owner, lock=True)
        row = await store.lock_request(db, owner)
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
        item = await store.lock_next_file(db, owner)
        if item:
            await remove_file(rt, db, item)
            row.next_attempt = now
        else:
            await store.remove_records(db, account)
            row.state = "complete"
            row.completed_at = now
        return True


async def erase_next(rt: Runtime):
    async with rt.db.begin() as db:
        entry = await store.next_due(db)
        if not entry:
            return False
        owner = entry.account_id
        entry.next_attempt = datetime.now(UTC) + timedelta(minutes=5)
    try:
        return await advance(rt, owner)
    except Fault, OSError, TimeoutError, OpenAIError, ValueError:
        # Retry after the lease. Never claim completion with outstanding provider work.
        return False
