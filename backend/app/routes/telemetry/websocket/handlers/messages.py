from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Dict

from fastapi import WebSocket

from ..manager import ConnectionManager


def _now_payload() -> Dict[str, Any]:
    now = datetime.now(timezone.utc)
    return {
        "timestamp": now.isoformat(),
        "server_time": now.timestamp(),
    }


async def handle_client_message(
    websocket: WebSocket,
    raw_message: str,
    manager: ConnectionManager,
) -> None:
    try:
        message = json.loads(raw_message)
    except json.JSONDecodeError:
        return

    message_type = message.get("type")
    if message_type == "ping":
        await websocket.send_json({"type": "pong", **_now_payload()})
        return

    if message_type == "subscribe":
        await websocket.send_json(
            {
                "type": "subscribed",
                "channels": message.get("channels", ["all"]),
            }
        )
        return

    if message_type == "status":
        await websocket.send_json(
            {
                "type": "status",
                "connected_at": manager.connection_info.get(websocket, {}).get(
                    "connected_at"
                ),
                "active_connections": len(manager.active_connections),
            }
        )


__all__ = ["handle_client_message"]
