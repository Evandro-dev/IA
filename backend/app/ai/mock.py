"""Deterministic offline provider for development. No SDK or HTTP client."""

import asyncio
from collections.abc import AsyncGenerator, Sequence
from typing import Any

from app.domain.context import Context
from app.domain.exceptions import Fault
from app.domain.references import RemoteFile
from app.schemas.ai.responses import Turn


async def simulated_events(
    body: Turn, context: Context, files: Sequence[RemoteFile]
) -> AsyncGenerator[dict[str, Any]]:
    command = body.text.split(maxsplit=1)[0].casefold() if body.text else ""
    yield {"type": "mock.processing"}
    await asyncio.sleep(0.08)
    if command == "/erro":
        raise Fault(502, "mock", "Erro simulado. A mensagem foi salva.")
    if command == "/saldo":
        raise Fault(402, "quota", "Saldo insuficiente (simulação).")
    if command == "/timeout":
        await asyncio.sleep(0.45)
        raise TimeoutError
    parts = ["**Simulação local** · Nenhuma IA externa foi consultada.", "Recebi sua mensagem."]
    if files:
        parts.append(f"Anexos locais disponíveis: {len(files)}.")
    parts.append(f"Contexto local: {len(context.messages)} mensagens anteriores.")
    if context.notes:
        parts.append(
            "Memória relevante (simulada)\n\n"
            + "\n".join("    " + s for s in context.notes.splitlines())
        )
    if command == "/contexto":
        parts.extend(
            [
                "    " + role + ": " + " ".join(value.split())[:300]
                for role, value in context.messages
                if role == "user"
            ]
        )
        if context.summary:
            parts.append("Resumo local disponível.")
    if command == "/codigo":
        parts.append("```python\nprint('Exemplo local')\n```")
    answer = "\n\n".join(parts)
    for i in range(0, len(answer), 24):
        await asyncio.sleep(0.5 if command == "/lento" else 0.025)
        yield {"type": "response.output_text.delta", "delta": answer[i : i + 24]}
    yield {
        "type": "response.completed",
        "response": {"status": "completed", "output": [], "mock": command or "local"},
    }
