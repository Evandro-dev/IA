"""Transfer only resources selected for a real, authorized turn."""

import asyncio
from contextlib import aclosing
from datetime import UTC, datetime, timedelta

from anyio import AsyncFile

import app.db.repositories.resources as store
from app.ai.files import TTL, download, inspect_text, upload
from app.core.runtime import Runtime
from app.db.models import Resource
from app.db.repositories.audit import notice
from app.db.repositories.ownership import owned
from app.domain.exceptions import missing
from app.domain.files import validate_header
from app.domain.gif import require_static_gif
from app.services.storage.objects import LOCAL, path_of, publish, verify


async def prepare(rt: Runtime, files: list[Resource]):
    for row in files:
        cached = (
            not row.remote.startswith(LOCAL)
            and row.remote_expires_at
            and row.remote_expires_at > datetime.now(UTC) + timedelta(minutes=1)
        )
        if not row.digest or (cached and row.mime != "image/gif"):
            continue
        path = await asyncio.to_thread(path_of, rt.cfg, row)
        await asyncio.to_thread(verify, path, row.digest)
        handle = await asyncio.to_thread(path.open, "rb")
        try:
            # Recheck even trusted digests. The library may contain generated artifacts.
            file = AsyncFile(handle)
            mime = validate_header(row.name, row.mime, await file.read(8192))
            await file.seek(0)
            if mime == "text/plain":
                await inspect_text(file)
            if mime == "image/gif":
                await asyncio.to_thread(require_static_gif, handle)
            if cached:
                continue
            reference = await upload(rt.ai, handle, row.name, mime, row.size)
        finally:
            await asyncio.to_thread(handle.close)
        async with rt.db.begin() as db:
            saved = await store.lock_transfer(db, row.id, row.owner)
            if not saved:
                raise missing()
            saved.mime = row.mime = mime
            saved.remote = row.remote = reference
            saved.remote_expires_at = datetime.now(UTC) + timedelta(seconds=TTL)
            notice(db, saved, "file.transferred")


async def capture(rt: Runtime, row: Resource):
    async with rt.db.begin() as db:
        item = await owned(db, Resource, row.owner, row.id, lock=True)
        if item.digest or item.deleting:
            return
        async with aclosing(download(rt.ai, item)) as chunks:
            await publish(db, rt.cfg, item, chunks)
        notice(db, item, "artifact.captured")
