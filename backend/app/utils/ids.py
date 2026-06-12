from __future__ import annotations
import os, time, hashlib, base64
from typing import Any, Iterable

# ---------- helpers de encoding ----------
def _to_bytes(x: Any) -> bytes:
    if x is None:
        return b"null"
    if isinstance(x, bytes):
        return x
    if isinstance(x, str):
        return x.encode("utf-8", "replace")
    return str(x).encode("utf-8", "replace")

def _b64url(data: bytes, length: int | None = None) -> str:
    s = base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")
    return s[:length] if length else s

# ---------- IDs curtos aleatórios (não determinísticos) ----------
def short_id(n: int = 16) -> str:
    """
    ID curto e único (não determinístico). Bom para request_id, job_id, etc.
    """
    return _b64url(os.urandom(n), length=n)

# ---------- IDs determinísticos/estáveis ----------
def stable_id(*parts: Iterable[Any], namespace: str | None = None, length: int = 20) -> str:
    """
    Gera um ID determinístico/estável a partir de `parts` (strings/bytes/objetos).
    Útil para idempotência (ex.: chaves de cache, nome de arquivo derivado, etc.).
    - namespace: string opcional para “salgar” o espaço de chaves.
    - length: tamanho final do ID.
    """
    h = hashlib.blake2b(digest_size=32, person=_to_bytes(namespace)[:16] if namespace else None)
    for p in parts:
        h.update(b"\x1f")
        h.update(_to_bytes(p))
    return _b64url(h.digest(), length=length)

# ---------- Last-Event-ID (SSE) ----------
def parse_last_event_id(value: str | None) -> int | None:
    """
    Converte o header Last-Event-ID em int (ou None).
    Aceita strings com espaços; se não conseguir converter, retorna None.
    """
    if not value:
        return None
    try:
        return int(str(value).strip())
    except Exception:
        return None

def next_event_id(last_id: int | None, step: int = 1) -> int:
    """
    Próximo id monotônico de evento SSE.
    """
    return (last_id or 0) + (step or 1)

def time_ordered_id(counter: int | None = None) -> int:
    """
    Gera um id numérico crescente baseado em time_ns com opcional 'counter'.
    Útil quando quer preservar ordenação temporal sem depender do Last-Event-ID do cliente.
    """
    base = time.time_ns()  # monotonicidade “boa o suficiente” em prática
    return base if counter is None else base + int(counter)
