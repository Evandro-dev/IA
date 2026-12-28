"""Private, owner-scoped content. PostgreSQL serializes publishing and cleanup."""

import asyncio
import hashlib
import os
import re
import shutil
from collections.abc import AsyncIterator, Awaitable, Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID, uuid4

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.domain.contracts import Fault, missing
from app.infra.models import Resource

MIB = 1024**2
LOCK = 703821
LOCAL = "local:"


def folder(cfg: Settings, owner: UUID):
    root = cfg.objects_dir
    if not root or root.is_symlink():
        raise Fault(503, "storage", "Volume local indisponível.")
    scope = root / owner.hex
    if scope.is_symlink() or scope.is_junction():
        raise missing()
    scope.mkdir(exist_ok=True, mode=0o700, parents=True)
    return scope


def path_of(cfg: Settings, item: Resource):
    if not item.digest or not re.fullmatch("[a-f0-9]{64}", item.digest):
        raise missing()
    path = folder(cfg, item.owner) / item.digest
    if path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1:
        raise missing()
    return path


async def lock(db: AsyncSession):
    await db.execute(text(f"select pg_advisory_xact_lock({LOCK})"))


def expired(item: Resource) -> bool:
    if item.digest and (item.saved or item.conversation_id or item.project_id):
        return False
    return item.expires_at is not None and item.expires_at <= datetime.now(UTC)


def available_local():
    # Expiry of a remote reference is independent from the local object.
    return (
        Resource.digest.is_(None)
        | Resource.saved.is_(True)
        | Resource.conversation_id.is_not(None)
        | Resource.project_id.is_not(None)
        | Resource.expires_at.is_(None)
        | (Resource.expires_at > func.now())
    )


async def usage(db: AsyncSession, owner: UUID | None):
    query = (
        select(Resource.owner, Resource.digest, func.max(Resource.size).label("size"))
        .where(Resource.digest.is_not(None))
        .group_by(Resource.owner, Resource.digest)
    )
    if owner:
        query = query.where(Resource.owner == owner)
    return int(await db.scalar(select(func.sum(query.subquery().c.size))) or 0)


def verify(path: Path, digest: str):
    with path.open("rb") as file:
        if hashlib.file_digest(file, "sha256").hexdigest() != digest:
            raise Fault(409, "integrity", "A verificação de integridade do arquivo falhou.")


async def publish(
    db: AsyncSession,
    cfg: Settings,
    item: Resource,
    chunks: AsyncIterator[bytes],
    *,
    authorize: Callable[[], Awaitable[object]] | None = None,
):
    directory = await asyncio.to_thread(folder, cfg, item.owner)
    tmp = directory / (uuid4().hex + ".part")
    hasher = hashlib.sha256()
    size = 0
    try:
        file = await asyncio.to_thread(tmp.open, "xb")
        try:
            async for chunk in chunks:
                size += len(chunk)
                if size > cfg.max_upload_mb * MIB:
                    raise Fault(413, "size", "Arquivo acima do limite.")
                if (await asyncio.to_thread(shutil.disk_usage, directory)).free < len(
                    chunk
                ) + cfg.storage_reserve_mib * MIB:
                    raise Fault(507, "disk", "Espaço livre insuficiente no volume local.")
                hasher.update(chunk)
                await asyncio.to_thread(file.write, chunk)
            await asyncio.to_thread(file.flush)
            await asyncio.to_thread(os.fsync, file.fileno())
        finally:
            await asyncio.to_thread(file.close)
        digest = hasher.hexdigest()
        # Authenticate after staging potentially slow input. Acquire row locks before the storage lock.
        if authorize:
            await authorize()
        await lock(db)
        exists = await db.scalar(
            select(Resource.id)
            .where(Resource.owner == item.owner, Resource.digest == digest)
            .limit(1)
        )
        if not exists and (
            await usage(db, item.owner) + size > cfg.storage_user_mib * MIB
            or await usage(db, None) + size > cfg.storage_total_mib * MIB
        ):
            raise Fault(
                507,
                "quota_storage",
                "Cota de armazenamento atingida. Gerencie os arquivos na biblioteca.",
            )
        dest = directory / digest
        if await asyncio.to_thread(dest.is_symlink):
            raise missing()
        if await asyncio.to_thread(dest.exists):
            if (await asyncio.to_thread(dest.stat)).st_nlink != 1:
                raise missing()
            await asyncio.to_thread(verify, dest, digest)
        else:
            await asyncio.to_thread(os.replace, tmp, dest)
        item.digest = digest
        item.size = size
    finally:
        await asyncio.to_thread(tmp.unlink, missing_ok=True)


async def local_chunks(cfg: Settings, item: Resource):
    path = await asyncio.to_thread(path_of, cfg, item)
    await asyncio.to_thread(verify, path, item.digest or "")
    file = await asyncio.to_thread(path.open, "rb")
    try:
        while data := await asyncio.to_thread(file.read, 128 * 1024):
            yield data
    finally:
        await asyncio.to_thread(file.close)


async def unlink_last(db: AsyncSession, cfg: Settings, item: Resource):
    if not item.digest:
        return
    await lock(db)
    other = await db.scalar(
        select(Resource.id)
        .where(Resource.owner == item.owner, Resource.digest == item.digest, Resource.id != item.id)
        .limit(1)
    )
    if not other:
        try:
            path = await asyncio.to_thread(path_of, cfg, item)
        except Fault as error:
            if error.status == 404:
                return
            raise
        await asyncio.to_thread(path.unlink, missing_ok=True)


def local_file(cfg: Settings, owner: UUID, name: str, mime: str, chat: UUID | None = None):
    return Resource(
        owner=owner,
        conversation_id=chat,
        kind="file",
        remote=LOCAL + uuid4().hex,
        name=name,
        mime=mime,
        size=0,
        expires_at=None if chat else datetime.now(UTC) + timedelta(hours=cfg.temporary_hours),
    )


async def sample(db: AsyncSession, cfg: Settings, owner: UUID, chat: UUID):
    async def chunks():
        yield b"# Simulacao local\n\nArtefato de teste. Nenhum servico externo foi executado."

    item = local_file(cfg, owner, "exemplo.md", "text/plain", chat)
    await publish(db, cfg, item, chunks())
    db.add(item)
    await db.flush()
    return item


def candidates(root: Path, cutoff: float):
    # Only inspect this application's private, generated path format.
    if not root.is_dir() or root.is_symlink():
        return []
    rows = []
    for scope in root.iterdir():
        if (
            not re.fullmatch("[0-9a-f]{32}", scope.name)
            or scope.is_symlink()
            or scope.is_junction()
            or not scope.is_dir()
        ):
            continue
        for file in scope.iterdir():
            if file.is_symlink() or not file.is_file() or file.stat().st_mtime > cutoff:
                continue
            if re.fullmatch(r"[0-9a-f]{32}\.part", file.name):
                file.unlink(missing_ok=True)
            elif re.fullmatch("[0-9a-f]{64}", file.name):
                rows.append((UUID(hex=scope.name), file.name))
    return rows


async def reconcile(rt):
    if not rt.cfg.objects_dir:
        return 0
    cutoff = (datetime.now(UTC) - timedelta(hours=rt.cfg.temporary_hours)).timestamp()
    entries = await asyncio.to_thread(candidates, rt.cfg.objects_dir, cutoff)
    count = 0
    from sqlalchemy import tuple_

    async with rt.db() as db:
        for index in range(0, len(entries), 250):
            batch = entries[index : index + 250]
            matches = await db.execute(
                select(Resource.owner, Resource.digest)
                .where(tuple_(Resource.owner, Resource.digest).in_(batch))
                .distinct()
            )
            count += len(batch) - len(matches.all())
    # Keep unidentified published objects intact for recovery. No file contents or paths in Redis.
    await rt.redis.set("ia:v1:storage:orphans", str(count), ex=7200)
    return count
