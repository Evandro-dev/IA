from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict

from ...websocket import get_websocket_manager
from ..buffer import event_buffer

logger = logging.getLogger(__name__)


def build_frontend_telemetry_message(event_data: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "type": "telemetry",
        "event": event_data.get("event", "unknown"),
        "payload": event_data.get("payload", {}),
        "source": "FRONTEND",
        "original_timestamp": event_data.get("timestamp"),
        "received_at": datetime.now(timezone.utc).isoformat(),
        "flow": "FE -> BE",
    }


async def forward_to_websocket(event_data: Dict[str, Any]) -> None:
    try:
        event_buffer.add(event_data)
        message = build_frontend_telemetry_message(event_data)
        await get_websocket_manager().broadcast(message)

        event_name = str(event_data.get("event") or "")
        if "error" in event_name or "failed" in event_name:
            logger.error(
                "Frontend error: %s - %s",
                event_name,
                event_data.get("payload", {}),
            )
    except Exception as exc:
        logger.debug("Erro ao encaminhar telemetria para WebSocket: %s", exc)


__all__ = ["build_frontend_telemetry_message", "forward_to_websocket"]
