from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import Owned
from app.db.models import Audit, Conversation, Resource, Run, Task
from app.domain.exceptions import Fault, missing


async def owned[T: Owned](
    db: AsyncSession, model: type[T], owner: UUID, id: UUID, *, lock: bool = False
) -> T:
    query = select(model).where(model.id == id, model.owner == owner)
    row = await db.scalar(query.with_for_update() if lock else query)
    if isinstance(row, Conversation) and row.removed_at:
        raise missing()
    if (
        isinstance(row, Resource)
        and row.conversation_id
        and await db.scalar(
            select(Conversation.removed_at).where(Conversation.id == row.conversation_id)
        )
    ):
        raise missing()
    if row is None:
        raise missing()
    return row


def visible_resources():
    return (
        ~select(Conversation.id)
        .where(Conversation.id == Resource.conversation_id, Conversation.removed_at.is_not(None))
        .exists()
    )


async def idle(db: AsyncSession, id: UUID):
    if await db.scalar(select(Run.id).where(Run.conversation_id == id, Run.status == "running")):
        raise Fault(409, "busy", "Aguarde a execução atual ou cancele-a.")


def enqueue_cleanup(db: AsyncSession, file: Resource):
    if file.deleting:
        return
    file.deleting = True
    db.add(
        Task(owner=file.owner, kind="cleanup", state="queued", payload={"resource": str(file.id)})
    )
    db.add(Audit(owner=file.owner, target=file.id, event="cleanup.queued"))


def notice(db: AsyncSession, row: Owned, event: str):
    db.add(Audit(owner=row.owner, target=row.id, event=event))


async def purge(db: AsyncSession, row: Conversation):
    if not row.removed_at or await db.scalar(
        select(Run.id).where(Run.conversation_id == row.id, Run.status == "running")
    ):
        return
    for resource in await db.scalars(
        select(Resource)
        .where(Resource.conversation_id == row.id, Resource.owner == row.owner)
        .with_for_update()
    ):
        resource.conversation_id = None
        if not resource.saved and not resource.project_id:
            enqueue_cleanup(db, resource)
    await db.flush()
    for request_id in await db.scalars(select(Run.request_id).where(Run.conversation_id == row.id)):
        db.add(Audit(owner=row.owner, target=request_id, event="request.deleted"))
    await db.execute(delete(Run).where(Run.conversation_id == row.id))
    notice(db, row, "conversation.deleted")
    await db.delete(row)
