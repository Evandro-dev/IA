from datetime import UTC, datetime
from uuid import UUID

from app.core.principal import Principal
from app.core.runtime import Runtime
from app.db.models import Memory
from app.db.repositories import memory as store
from app.db.repositories.accounts import require_account
from app.db.repositories.audit import notice
from app.db.repositories.memory import add_memory, remove_memory
from app.domain.exceptions import Fault
from app.schemas.workspace.memory import Note
from app.services.workspace.memory import scope


async def notes(
    rt: Runtime, user: Principal, id: UUID | None = None, project_id: UUID | None = None
) -> dict[str, str]:
    async with rt.db() as db:
        cond = await scope(db, user.id, id, project_id)
        rows = await store.read_notes(db, cond)
        return dict(rows.all())


async def entries(
    rt: Runtime, user: Principal, id: UUID | None = None, project_id: UUID | None = None
):
    async with rt.db() as db:
        cond = await scope(db, user.id, id, project_id)
        rows = await store.read_notes(db, cond, details=True)
        return [dict(row) for row in rows.mappings()]


async def remember(
    rt: Runtime,
    user: Principal,
    key: str,
    body: Note,
    id: UUID | None = None,
    project_id: UUID | None = None,
) -> Note:
    async with rt.db.begin() as db:
        await require_account(db, user.id, lock=True)
        cond = await scope(db, user.id, id, project_id, write=True)
        row = await store.locked(db, cond, key)
        if body.version is not None and body.version != (row.version if row else 0):
            raise Fault(409, "conflict", "A memória mudou. Atualize antes de salvar.")
        if row:
            if row.text != body.text:
                row.text = body.text
                row.version += 1
                row.updated_at = datetime.now(UTC)
        else:
            row = Memory(
                owner=user.id, conversation_id=id, project_id=project_id, key=key, text=body.text
            )
            add_memory(db, row)
            await db.flush()
        notice(db, row, "memory.saved")
        return Note(text=row.text, version=row.version)


async def forget(
    rt: Runtime,
    user: Principal,
    key: str,
    id: UUID | None = None,
    project_id: UUID | None = None,
    version: int | None = None,
):
    async with rt.db.begin() as db:
        await require_account(db, user.id, lock=True)
        cond = await scope(db, user.id, id, project_id, write=True)
        row = await store.locked(db, cond, key)
        if row:
            if version is not None and row.version != version:
                raise Fault(409, "conflict", "A memória mudou. Atualize antes de excluir.")
            notice(db, row, "memory.deleted")
            await remove_memory(db, row)
