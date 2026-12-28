from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Path
from pydantic import Field
from sqlalchemy import select

from app.auth import User
from app.core.dependencies import RT
from app.domain.contracts import Fault, Input
from app.infra.models import Account, Memory
from app.services.memory import scope
from app.services.records import notice

router = APIRouter(tags=["memory"])
Key = Annotated[str, Path(pattern=r"^[A-Za-z0-9_-]{1,60}$")]


class Note(Input):
    text: str = Field(min_length=1, max_length=2000)
    version: int | None = Field(None, ge=0)


@router.get("/memory")
@router.get("/conversations/{id}/memory")
async def notes(
    rt: RT, user: User, id: UUID | None = None, project_id: UUID | None = None
) -> dict[str, str]:
    async with rt.db() as db:
        cond = await scope(db, user.id, id, project_id)
        rows = await db.execute(select(Memory.key, Memory.text).where(cond).order_by(Memory.key))
        return dict(rows.all())


@router.get("/memory/entries")
async def entries(rt: RT, user: User, id: UUID | None = None, project_id: UUID | None = None):
    async with rt.db() as db:
        cond = await scope(db, user.id, id, project_id)
        rows = await db.execute(
            select(Memory.key, Memory.text, Memory.version, Memory.updated_at, Memory.origin)
            .where(cond)
            .order_by(Memory.key)
        )
        return [dict(row) for row in rows.mappings()]


@router.put("/memory/{key}")
@router.put("/conversations/{id}/memory/{key}")
async def remember(
    rt: RT, user: User, key: Key, body: Note, id: UUID | None = None, project_id: UUID | None = None
) -> Note:
    async with rt.db.begin() as db:
        await db.get(Account, user.id, with_for_update=True)
        cond = await scope(db, user.id, id, project_id, write=True)
        row = await db.scalar(select(Memory).where(cond, Memory.key == key).with_for_update())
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
            db.add(row)
            await db.flush()
        notice(db, row, "memory.saved")
        return Note(text=row.text, version=row.version)


@router.delete("/memory/{key}", status_code=204)
@router.delete("/conversations/{id}/memory/{key}", status_code=204)
async def forget(
    rt: RT,
    user: User,
    key: Key,
    id: UUID | None = None,
    project_id: UUID | None = None,
    version: int | None = None,
):
    async with rt.db.begin() as db:
        await db.get(Account, user.id, with_for_update=True)
        cond = await scope(db, user.id, id, project_id, write=True)
        row = await db.scalar(select(Memory).where(cond, Memory.key == key).with_for_update())
        if row:
            if version is not None and row.version != version:
                raise Fault(409, "conflict", "A memória mudou. Atualize antes de excluir.")
            notice(db, row, "memory.deleted")
            await db.delete(row)
