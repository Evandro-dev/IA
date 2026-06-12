from __future__ import annotations

import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from ..handlers import handle_client_message
from ..manager import manager

logger = logging.getLogger(__name__)
router = APIRouter()


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    await manager.connect(
        websocket,
        {"user_agent": websocket.headers.get("user-agent", "")},
    )

    try:
        while True:
            raw_message = await websocket.receive_text()
            await handle_client_message(websocket, raw_message, manager)
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as exc:
        logger.error("Erro WebSocket: %s", exc, exc_info=True)
        manager.disconnect(websocket)


@router.get("/ws/connections")
async def get_ws_connections():
    return manager.get_connection_stats()


__all__ = ["get_ws_connections", "router", "websocket_endpoint"]
