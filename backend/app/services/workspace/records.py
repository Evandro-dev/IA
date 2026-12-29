from sqlalchemy.ext.asyncio import AsyncSession

import app.db.repositories.purge as store
from app.db.models import Conversation, Resource, Task
from app.db.repositories.audit import notice, record
from app.db.repositories.conversations import remove_conversation
from app.db.repositories.tasks import add_task


def enqueue_cleanup(db: AsyncSession, file: Resource):
    if file.deleting:
        return
    file.deleting = True
    add_task(
        db,
        Task(owner=file.owner, kind="cleanup", state="queued", payload={"resource": str(file.id)}),
    )
    record(db, owner=file.owner, target=file.id, event="cleanup.queued")


async def purge(db: AsyncSession, row: Conversation):
    if not row.removed_at or await store.running(db, row.id):
        return
    for resource in await store.lock_files(db, row.id, row.owner):
        resource.conversation_id = None
        if not resource.saved and not resource.project_id:
            enqueue_cleanup(db, resource)
    await db.flush()
    for request_id in await store.requests(db, row.id):
        record(db, owner=row.owner, target=request_id, event="request.deleted")
    await store.delete_runs(db, row.id)
    notice(db, row, "conversation.deleted")
    await remove_conversation(db, row)
