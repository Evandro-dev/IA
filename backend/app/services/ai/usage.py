from uuid import UUID

import app.db.repositories.runs as store
from app.core.principal import Principal
from app.core.runtime import Runtime
from app.domain.exceptions import missing


async def lookup(rt: Runtime, user: Principal, request_id: UUID):
    async with rt.db() as db:
        row = await store.by_request(db, user.id, request_id)
        if not row or not row.conversation_id or await store.removed_at(db, row.conversation_id):
            raise missing()
        return {"id": row.conversation_id, "state": row.status}


async def usage(rt: Runtime, user: Principal):
    async with rt.db() as db:
        rows = await store.usage(db, user.id)
        return [dict(row) for row in rows.mappings()]
