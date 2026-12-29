from fastapi import APIRouter

from app.core.dependencies import RT
from app.services import monitoring

router = APIRouter()


@router.get("/admin/metrics", tags=["monitoring"])
async def metrics(rt: RT):
    return await monitoring.metrics(rt)
