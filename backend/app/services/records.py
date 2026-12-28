from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Audit, Conversation, Resource, Run, Task
from app.db.repositories.audit import notice


def enqueue_cleanup(db: AsyncSession, file: Resource):
    if file.deleting:
        return
    file.deleting = True
    db.add(
        Task(owner=file.owner, kind="cleanup", state="queued", payload={"resource": str(file.id)})
    )
    db.add(Audit(owner=file.owner, target=file.id, event="cleanup.queued"))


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
