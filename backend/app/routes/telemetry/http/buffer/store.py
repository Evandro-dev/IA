from __future__ import annotations

from collections import deque
from typing import Any, Deque, Dict, List


class TelemetryEventBuffer:
    def __init__(self, max_size: int = 50) -> None:
        self._events: Deque[Dict[str, Any]] = deque(maxlen=max_size)

    def add(self, event: Dict[str, Any]) -> None:
        self._events.append(dict(event))

    def latest(self, limit: int = 10) -> List[Dict[str, Any]]:
        normalized_limit = max(0, int(limit))
        if normalized_limit <= 0:
            return []
        return list(self._events)[-normalized_limit:]

    def clear(self) -> None:
        self._events.clear()

    def __len__(self) -> int:
        return len(self._events)


event_buffer = TelemetryEventBuffer()


__all__ = ["TelemetryEventBuffer", "event_buffer"]
