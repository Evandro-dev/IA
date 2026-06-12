from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional


def telemetry_flow_for_event(event: str) -> tuple[str, str]:
    if "openai" in event:
        return "BE -> OPENAI", "OPENAI"
    if "backend" in event or event.startswith("backend."):
        return "FE -> BE -> OPENAI", "BACKEND"
    if "error" in event or "exception" in event:
        return "BE -> ERROR", "BACKEND"
    return "BE -> FE", "BACKEND"


def format_backend_payload(
    event: str,
    data: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    now = datetime.now(timezone.utc)
    flow, source = telemetry_flow_for_event(event)
    return {
        "event": event,
        "payload": data or {},
        "timestamp": now.isoformat(),
        "server_time": now.timestamp(),
        "flow": flow,
        "source": source,
    }


__all__ = ["format_backend_payload", "telemetry_flow_for_event"]
