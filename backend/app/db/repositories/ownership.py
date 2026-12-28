from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import Owned
from app.db.models import Conversation, Resource, Run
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
