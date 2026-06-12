# app/infra/sse.py
from __future__ import annotations

import json
from typing import Any, AsyncIterator, Optional

from starlette.responses import StreamingResponse
from starlette.background import BackgroundTask


def format_sse(event: str, data: Any, event_id: Optional[str] = None) -> bytes:
    """
    Formata um evento no padrão SSE.
    Retorna bytes prontos para serem enviados.
    """
    lines = []
    if event_id:
        lines.append(f"id: {event_id}")
    lines.append(f"event: {event}")
    # Converte data para JSON se não for string
    if not isinstance(data, str):
        data = json.dumps(data, ensure_ascii=False)
    for line in data.splitlines():
        lines.append(f"data: {line}")
    lines.append("")  # linha em branco obrigatória
    return ("\n".join(lines) + "\n").encode("utf-8")


def sse_response(
    generator: AsyncIterator[bytes],
    *,
    background: BackgroundTask | None = None,
) -> StreamingResponse:
    """
    Cria uma resposta HTTP pronta para SSE com headers apropriados.
    """
    return StreamingResponse(
        generator,
        status_code=200,
        media_type="text/event-stream; charset=utf-8",
        headers={
            "Cache-Control": "no-store",
            "Connection": "keep-alive",
        },
        background=background,
    )