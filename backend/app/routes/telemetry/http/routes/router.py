from __future__ import annotations

import logging
from typing import Any, Dict

from fastapi import APIRouter, BackgroundTasks, Request

from ...websocket import router as ws_router
from ..buffer import event_buffer
from ..forwarder import forward_to_websocket

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/telemetry", tags=["telemetry"])
router.include_router(ws_router)


@router.post("")
@router.post("/")
async def receive_telemetry(request: Request, background_tasks: BackgroundTasks):
    try:
        data: Dict[str, Any] = await request.json()
        background_tasks.add_task(forward_to_websocket, data)
        return {
            "status": "received",
            "event": data.get("event"),
            "forwarded": True,
        }
    except Exception as exc:
        logger.error("Erro ao processar telemetria: %s", exc, exc_info=True)
        return {"status": "error", "message": str(exc)}, 400


@router.get("/events")
async def get_events(limit: int = 10):
    return {
        "total": len(event_buffer),
        "events": event_buffer.latest(limit),
    }


@router.delete("/events")
async def clear_events():
    event_buffer.clear()
    return {"status": "cleared"}


__all__ = ["clear_events", "get_events", "receive_telemetry", "router"]
