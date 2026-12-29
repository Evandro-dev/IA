from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Run, Task


async def probe(db: AsyncSession):
    await db.execute(text("SELECT 1 FROM accounts LIMIT 1"))


async def operations(db: AsyncSession):
    states = await db.execute(select(Task.state, func.count()).group_by(Task.state))
    usage = await db.execute(
        select(
            func.sum(Run.input_tokens),
            func.sum(Run.output_tokens),
            func.sum(Run.estimated_microusd),
        )
    )
    tokens, out, cost = usage.one()
    queue = await db.execute(
        select(
            Task.kind,
            Task.state,
            func.count().label("count"),
            func.min(Task.created_at).label("oldest"),
            func.sum(Task.attempts).label("attempts"),
        )
        .where(Task.kind.in_(("capture", "cleanup")), Task.state != "done")
        .group_by(Task.kind, Task.state)
    )
    return states.all(), tokens, out, cost, queue.mappings().all()
