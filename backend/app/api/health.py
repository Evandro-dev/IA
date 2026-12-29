from fastapi import APIRouter

from app.core.dependencies import DB, RT
from app.services.monitoring import readiness

router = APIRouter(tags=["monitoring"])


@router.get("/health/live")
@router.head("/health/live", include_in_schema=False)
async def live():
    return {"status": "ok"}


@router.get("/health/ready")
async def ready(rt: RT, db: DB):
    await readiness(db, rt)
    return {"status": "ready"}
