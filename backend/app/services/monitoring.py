from sqlalchemy.ext.asyncio import AsyncSession

from app.core.runtime import Runtime
from app.db.repositories.monitoring import operations, probe
from app.services.mail.events import metrics as mail_metrics


async def readiness(db: AsyncSession, rt: Runtime):
    # The session checks out a PostgreSQL connection only on the first query.
    await rt.redis.ping()
    await probe(db)


async def metrics(rt: Runtime):
    async with rt.db() as db:
        states, tokens, out, cost, queue = await operations(db)
    return {
        "mail": await mail_metrics(rt),
        "maintenance": [dict(r) for r in queue],
        "tasks": {status: count for status, count in states},
        "orphan_objects": await rt.redis.get("ia:v1:storage:orphans"),
        "worker": bool(await rt.redis.get("ia:v1:worker")),
        "input": tokens,
        "output": out,
        "estimated_microusd": cost,
    }
