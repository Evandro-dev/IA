from __future__ import annotations

import os
import time
import json
import asyncio
from typing import Any, Dict, List, Optional
from collections import defaultdict, deque

def _now_ns() -> int:
    return time.time_ns()

def _scrub(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Reduz risco de vazamento/ruído: corta campos grandes/sensíveis."""
    if not isinstance(payload, dict):
        return payload
    out = {}
    for k, v in payload.items():
        if k in {"arguments", "output", "code", "html"}:
            try:
                s = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
                out[k] = (s[:2000] + "…[truncated]") if len(s) > 2000 else s
            except Exception:
                out[k] = "[unserializable]"
        else:
            out[k] = v
    return out

class AiTelemetry:
    def __init__(self, enabled: bool = True, max_per_response: int = 400) -> None:
        self.enabled = enabled
        self.max_per_response = max_per_response
        self._subs: set[asyncio.Queue] = set()
        self._buffers: dict[str, deque] = defaultdict(lambda: deque(maxlen=self.max_per_response))
        self._lock = asyncio.Lock()

    async def emit(
        self,
        event: str,
        payload: Dict[str, Any] | None = None,
        *,
        response_id: Optional[str] = None,
        request_id: Optional[str] = None,
        tags: Optional[List[str]] = None,
    ) -> None:
        if not self.enabled:
            return
        rec = {
            "ts": _now_ns(),
            "event": event,
            "payload": _scrub(payload or {}),
            "response_id": response_id,
            "request_id": request_id,
            "tags": tags or [],
        }
        async with self._lock:
            if response_id:
                self._buffers[response_id].append(rec)
        # fanout best-effort
        dead: List[asyncio.Queue] = []
        for q in list(self._subs):
            try:
                q.put_nowait(rec)
            except asyncio.QueueFull:
                dead.append(q)
        for q in dead:
            self._subs.discard(q)

    def subscribe(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=2000)
        self._subs.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue) -> None:
        self._subs.discard(q)

    def last(self, response_id: str, n: int = 200) -> List[Dict[str, Any]]:
        buf = self._buffers.get(response_id)
        if not buf:
            return []
        return list(buf)[-n:]

    @classmethod
    def from_env(cls) -> "AiTelemetry":
        enabled = (os.getenv("AI_TELEMETRY", "1") != "0")
        max_items = int(os.getenv("AI_TELEMETRY_MAX_PER_RESPONSE", "400"))
        return cls(enabled=enabled, max_per_response=max_items)

TELEMETRY = AiTelemetry.from_env()

__all__ = ["AiTelemetry", "TELEMETRY"]
