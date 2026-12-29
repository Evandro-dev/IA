from uuid import UUID

import app.db.repositories.containers as store
from app.ai import containers
from app.core.principal import Principal
from app.core.rate_limit import throttle
from app.core.runtime import Runtime
from app.db.models import Conversation, Resource
from app.db.repositories.audit import notice
from app.db.repositories.ownership import idle, owned
from app.db.repositories.resources import add_resource
from app.domain.exceptions import Fault, missing
from app.schemas.common import Title
from app.schemas.workspace.files import FileView
from app.services.storage.transfers import prepare
from app.services.workspace.records import enqueue_cleanup


async def lookup(rt: Runtime, user: Principal, key: UUID) -> Resource:
    async with rt.db() as db:
        row = await owned(db, Resource, user.id, key)
        if row.kind != "container" or row.deleting:
            raise missing()
        return row


async def create(rt: Runtime, user: Principal, body: Title) -> FileView:
    if not rt.cfg.openai_code_interpreter:
        raise Fault(403, "tool_denied", "Containers desativados.")
    await throttle(rt, f"container:{user.id}", 3)
    remote = await containers.create(rt.ai, body.title)
    async with rt.db.begin() as db:
        row = Resource(
            owner=user.id, remote=remote, kind="container", name=body.title, mime="", size=0
        )
        add_resource(db, row)
        await db.flush()
        notice(db, row, "container.created")
        return FileView.model_validate(row)


async def list_owned(rt: Runtime, user: Principal) -> list[FileView]:
    async with rt.db() as db:
        rows = await store.list_owned(db, user.id)
        return [FileView.model_validate(row) for row in rows]


async def get(rt: Runtime, user: Principal, key: UUID) -> FileView:
    return FileView.model_validate(await lookup(rt, user, key))


async def attach(rt: Runtime, user: Principal, key: UUID, file_id: UUID) -> FileView:
    if not rt.cfg.openai_code_interpreter:
        raise Fault(403, "tool_denied", "Containers desativados.")
    container = await lookup(rt, user, key)
    async with rt.db() as db:
        file = await owned(db, Resource, user.id, file_id)
        if file.kind != "file" or file.deleting:
            raise missing()
    await prepare(rt, [file])
    remote = await containers.attach(rt.ai, container, file)
    async with rt.db.begin() as db:
        holder = await owned(db, Resource, user.id, key, lock=True)
        if holder.deleting:
            raise missing()
        item = Resource(
            owner=user.id,
            kind="artifact",
            remote=remote,
            parent=holder.remote,
            conversation_id=holder.conversation_id,
            name=file.name,
            mime=file.mime,
            size=file.size,
        )
        add_resource(db, item)
        await db.flush()
        notice(db, item, "container.attached")
        return FileView.model_validate(item)


async def synchronize(rt: Runtime, user: Principal, key: UUID) -> list[FileView]:
    container = await lookup(rt, user, key)
    discovered = []
    async for entry in containers.discover(rt.ai, container):
        discovered.append(entry)
        if len(discovered) >= 100:
            break
    async with rt.db.begin() as db:
        holder = await owned(db, Resource, user.id, key, lock=True)
        if holder.deleting:
            raise missing()
        for remote, name, size in discovered:
            await store.attach_remote(db, user.id, remote, holder, name, size)
        notice(db, holder, "container.sync")
        items = await store.attachments(db, holder.remote, user.id)
        return [FileView.model_validate(item) for item in items]


async def remove(rt: Runtime, user: Principal, key: UUID):
    async with rt.db.begin() as db:
        row = await owned(db, Resource, user.id, key, lock=True)
        if row.kind != "container":
            raise missing()
        if row.conversation_id:
            await idle(db, row.conversation_id)
            chat = await owned(db, Conversation, user.id, row.conversation_id)
            if chat.container == row.remote:
                chat.container = None
        items = await store.lock_attachments(db, user.id, row.remote)
        for item in items:
            enqueue_cleanup(db, item)
        enqueue_cleanup(db, row)
    return {"status": "queued"}
