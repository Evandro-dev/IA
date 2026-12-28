from fastapi import APIRouter

from app.auth import User
from app.core.dependencies import RT
from app.domain.contracts import Input, Mode, missing
from app.infra.models import Account, Audit

router = APIRouter(tags=["preferences"])


class Preferences(Input):
    mode: Mode = "auto"


@router.get("/settings")
async def settings(rt: RT, user: User) -> Preferences:
    async with rt.db() as db:
        row = await db.get(Account, user.id)
        if not row:
            raise missing()
        return Preferences.model_validate({"mode": row.preferences.get("mode", "auto")})


@router.put("/settings")
async def update(rt: RT, user: User, body: Preferences) -> Preferences:
    async with rt.db.begin() as db:
        row = await db.get(Account, user.id, with_for_update=True)
        if not row:
            raise missing()
        row.preferences = {**row.preferences, **body.model_dump()}
        row.preferences_version += 1
        db.add(Audit(owner=user.id, target=user.id, event="settings.updated"))
        return body
