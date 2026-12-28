from uuid import UUID

from fastapi import APIRouter
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.ai import containers
from app.auth import User, throttle
from app.core.dependencies import RT
from app.db.models import Conversation, Resource
from app.db.repositories.audit import notice
from app.db.repositories.ownership import idle, owned, visible_resources
from app.domain.exceptions import Fault, missing
from app.schemas.common import Title
from app.schemas.workspace.files import FileView
from app.services.records import enqueue_cleanup
from app.services.transfers import prepare

router = APIRouter(prefix="/containers", tags=["containers"])


async def lookup(rt: RT, user: User, key: UUID) -> Resource:
    async with rt.db() as db:
        row = await owned(db, Resource, user.id, key)
        if row.kind != "container" or row.deleting:
            raise missing()
        return row


@router.post("", status_code=201)
async def create(rt: RT, user: User, body: Title) -> FileView:
    if not rt.cfg.openai_code_interpreter:
        raise Fault(403, "tool_denied", "Containers desativados.")
    await throttle(rt, f"container:{user.id}", 3)
    remote = await containers.create(rt.ai, body.title)
    async with rt.db.begin() as db:
        row = Resource(
            owner=user.id, remote=remote, kind="container", name=body.title, mime="", size=0
        )
        db.add(row)
        await db.flush()
        notice(db, row, "container.created")
        return FileView.model_validate(row)


@router.get("")
async def list_owned(rt: RT, user: User) -> list[FileView]:
    async with rt.db() as db:
        rows = await db.scalars(
            select(Resource)
            .where(
                Resource.owner == user.id,
                Resource.kind == "container",
                Resource.deleting.is_(False),
                visible_resources(),
            )
            .order_by(Resource.created_at.desc())
            .limit(100)
        )
        return [FileView.model_validate(row) for row in rows]


@router.get("/{key}")
async def get(rt: RT, user: User, key: UUID) -> FileView:
    return FileView.model_validate(await lookup(rt, user, key))


@router.post("/{key}/files/{file_id}", status_code=201)
async def attach(rt: RT, user: User, key: UUID, file_id: UUID) -> FileView:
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
        db.add(item)
        await db.flush()
        notice(db, item, "container.attached")
        return FileView.model_validate(item)


@router.post("/{key}/sync")
async def synchronize(rt: RT, user: User, key: UUID) -> list[FileView]:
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
            await db.execute(
                insert(Resource)
                .values(
                    owner=user.id,
                    kind="artifact",
                    remote=remote,
                    parent=holder.remote,
                    conversation_id=holder.conversation_id,
                    name=name,
                    mime="application/octet-stream",
                    size=size,
                )
                .on_conflict_do_nothing()
            )
        notice(db, holder, "container.sync")
        items = await db.scalars(
            select(Resource)
            .where(
                Resource.parent == holder.remote,
                Resource.owner == user.id,
                Resource.deleting.is_(False),
                visible_resources(),
            )
            .limit(100)
        )
        return [FileView.model_validate(item) for item in items]


@router.delete("/{key}", status_code=202)
async def remove(rt: RT, user: User, key: UUID):
    async with rt.db.begin() as db:
        row = await owned(db, Resource, user.id, key, lock=True)
        if row.kind != "container":
            raise missing()
        if row.conversation_id:
            await idle(db, row.conversation_id)
            chat = await owned(db, Conversation, user.id, row.conversation_id)
            if chat.container == row.remote:
                chat.container = None
        items = await db.scalars(
            select(Resource)
            .where(Resource.owner == user.id, Resource.parent == row.remote)
            .with_for_update()
        )
        for item in items:
            enqueue_cleanup(db, item)
        enqueue_cleanup(db, row)
    return {"status": "queued"}
