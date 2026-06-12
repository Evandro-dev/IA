# app/api/routes/monitoring/ai_devtools.py
from __future__ import annotations

import asyncio
import json
from typing import AsyncGenerator, Optional

from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse, StreamingResponse

# Telemetria (singleton). Se não existir no ambiente, crie um no-op compatível.
try:
    from app.api.openai.observability import TELEMETRY  # type: ignore
except Exception:  # pragma: no cover
    class _NoopTelemetry:
        def subscribe(self):
            return asyncio.Queue()
        def unsubscribe(self, q): ...
        async def emit(self, *a, **k): ...
        def last(self, *a, **k): return []
    TELEMETRY = _NoopTelemetry()  # type: ignore


router = APIRouter(prefix="/api/dev/ai", tags=["devtools"])


def _sse(event: str, data: dict) -> bytes:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False, default=str)}\n\n".encode("utf-8")


@router.get("/tail")
async def tail(
    response_id: Optional[str] = Query(None, description="Filtra por response_id"),
    event_filter: Optional[str] = Query(None, description="Ex.: ux.kind, text.delta, block.open..."),
) -> StreamingResponse:
    """
    Stream de telemetria (SSE).

    Exemplos:
      /api/dev/ai/tail
      /api/dev/ai/tail?response_id=resp_123
      /api/dev/ai/tail?event_filter=ux.kind
    """
    async def gen() -> AsyncGenerator[bytes, None]:
        q: asyncio.Queue = TELEMETRY.subscribe()

        async def keepalive_task():
            # injeta um “registro sintético” na fila do assinante a cada 15s
            try:
                while True:
                    await asyncio.sleep(15)
                    try:
                        q.put_nowait({
                            "event": "keepalive",
                            "payload": {"ts": True},
                        })
                    except Exception:
                        pass
            except asyncio.CancelledError:
                return

        ka = asyncio.create_task(keepalive_task())
        try:
            # hello
            yield _sse("ready", {"ok": True, "response_id": response_id, "event_filter": event_filter})

            # loop principal
            while True:
                rec = await q.get()

                # filtros
                if response_id and rec.get("response_id") != response_id:
                    continue
                if event_filter and (rec.get("event") != event_filter):
                    continue

                # evento + payload bruto (como foi emitido)
                yield _sse(rec.get("event") or "event", rec)
        except asyncio.CancelledError:
            return
        finally:
            ka.cancel()
            TELEMETRY.unsubscribe(q)

    return StreamingResponse(gen(), media_type="text/event-stream")


@router.get("/last")
async def last(response_id: str, n: int = 200) -> JSONResponse:
    """Retorna os últimos N registros da resposta informada."""
    items = TELEMETRY.last(response_id, n=n)
    return JSONResponse({"response_id": response_id, "items": items})


@router.get("/health")
async def health() -> JSONResponse:
    return JSONResponse({"ok": True})
