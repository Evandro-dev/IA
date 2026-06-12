from __future__ import annotations

try:
    from app.api.openai.observability.ai import TELEMETRY as _TELEMETRY
except Exception:
    class _NoopTelemetry:
        async def emit(self, *args, **kwargs):
            return

    _TELEMETRY = _NoopTelemetry()

TELEMETRY = _TELEMETRY

__all__ = ["TELEMETRY"]
