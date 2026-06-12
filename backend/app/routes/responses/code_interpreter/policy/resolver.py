from __future__ import annotations

import asyncio
import os
from typing import Any, Dict, Iterable, List, Optional

from app.core.settings import settings

from ...policies import (
    decide_code_interpreter_policy,
    has_code_interpreter_intent,
    normalize_text,
)
from ...policies.modeling.learning import record_policy_decision


CI_MEMORY_LIMITS = {"1g", "4g", "16g", "64g"}
CI_CONTAINER_MODES = {"auto", "explicit"}
_ATTACHMENT_HINT_LIMIT = 6


def _normalize_memory_limit(value: Any) -> str:
    raw = str(value or "").strip().lower()
    return raw if raw in CI_MEMORY_LIMITS else "1g"


def _normalize_container_mode(value: Any) -> str:
    raw = str(value or "").strip().lower()
    return raw if raw in CI_CONTAINER_MODES else "auto"


def _normalize_attachment_hint(data: Any) -> Optional[Dict[str, Any]]:
    if not isinstance(data, dict):
        return None

    file_id = str(data.get("file_id") or "").strip()
    filename = str(data.get("filename") or "").strip()
    extension = str(data.get("extension") or "").strip().lower()
    purpose = str(data.get("purpose") or "").strip().lower()
    try:
        size_bytes = int(data.get("bytes")) if data.get("bytes") is not None else None
    except Exception:
        size_bytes = None

    if not (file_id or filename):
        return None

    return {
        "file_id": file_id or None,
        "filename": filename or None,
        "extension": extension or None,
        "purpose": purpose or None,
        "bytes": size_bytes,
    }


def _normalize_attachment_hints(values: Iterable[Any]) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    for value in values:
        hint = _normalize_attachment_hint(value)
        if hint:
            items.append(hint)
        if len(items) >= _ATTACHMENT_HINT_LIMIT:
            break
    return items


def _normalize_policy(data: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    data = data or {}

    try:
        confidence = float(data.get("confidence", 0.0))
    except Exception:
        confidence = 0.0
    confidence = max(0.0, min(1.0, confidence))

    container_mode = _normalize_container_mode(data.get("container_mode"))
    reuse_container = bool(data.get("reuse_container"))
    memory_limit = _normalize_memory_limit(data.get("memory_limit"))

    if confidence < 0.7:
        container_mode = "auto"
        reuse_container = False

    return {
        "container_mode": container_mode,
        "reuse_container": reuse_container,
        "memory_limit": memory_limit,
        "confidence": confidence,
        "reason": normalize_text(data.get("reason")),
    }


def normalize_code_interpreter_policy(data: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    return _normalize_policy(data)


def should_infer_code_interpreter_policy(
    *,
    ci_enabled: bool,
    file_ids: Optional[List[str]] = None,
    previous_container_id: Optional[str] = None,
    memory_limit: Optional[str] = None,
    user_text: Optional[str] = None,
    context_text: Optional[str] = None,
) -> bool:
    if not getattr(settings, "OPENAI_ENABLE_CODE_INTERPRETER_POLICY", True):
        return False
    if not ci_enabled:
        return False

    if memory_limit and str(memory_limit).strip():
        return True
    if file_ids:
        return True

    has_container_history = bool(previous_container_id and str(previous_container_id).strip())
    if has_container_history and has_code_interpreter_intent(user_text, context_text):
        return True

    return has_code_interpreter_intent(user_text, context_text)


async def _retrieve_attachment_hint(client, file_id: str) -> Optional[Dict[str, Any]]:
    try:
        fobj = await client.files.retrieve(file_id)
    except Exception:
        return {"file_id": file_id}

    filename = str(getattr(fobj, "filename", None) or getattr(fobj, "name", "") or "").strip()
    extension = os.path.splitext(filename.lower())[1] if filename else ""
    return {
        "file_id": file_id,
        "filename": filename or None,
        "extension": extension or None,
        "purpose": str(getattr(fobj, "purpose", "") or "").strip() or None,
        "bytes": getattr(fobj, "bytes", None),
    }


async def build_code_interpreter_attachment_hints(client, file_ids: Optional[List[str]]) -> List[Dict[str, Any]]:
    normalized_ids = [
        str(file_id or "").strip()
        for file_id in (file_ids or [])
        if str(file_id or "").strip()
    ]
    if not normalized_ids:
        return []

    tasks = [
        _retrieve_attachment_hint(client, file_id)
        for file_id in list(dict.fromkeys(normalized_ids))[:_ATTACHMENT_HINT_LIMIT]
    ]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    hints: List[Dict[str, Any]] = []
    for result in results:
        if isinstance(result, Exception):
            continue
        hint = _normalize_attachment_hint(result)
        if hint:
            hints.append(hint)
    return hints


async def infer_code_interpreter_policy(
    client,
    *,
    user_text: Optional[str] = None,
    context_text: Optional[str] = None,
    attachment_hints: Optional[List[Dict[str, Any]]] = None,
    model: Optional[str] = None,
    previous_container_id: Optional[str] = None,
) -> Dict[str, Any]:
    del client, model

    current_text = normalize_text(user_text)
    recent_context = normalize_text(context_text)
    normalized_hints = _normalize_attachment_hints(attachment_hints or [])

    if not current_text and not recent_context and not normalized_hints:
        return _normalize_policy(None)

    policy = _normalize_policy(
        decide_code_interpreter_policy(
            user_text=current_text,
            context_text=recent_context,
            attachment_hints=normalized_hints,
            previous_container_id=previous_container_id,
        )
    )
    record_policy_decision(
        kind="ci",
        text=current_text,
        decision=policy,
        enabled=bool(getattr(settings, "OPENAI_ENABLE_POLICY_TELEMETRY", False)),
        include_text=bool(getattr(settings, "OPENAI_POLICY_TELEMETRY_INCLUDE_TEXT", False)),
        text_limit=int(getattr(settings, "OPENAI_POLICY_TELEMETRY_TEXT_LIMIT", 500) or 0),
    )
    return policy


__all__ = [
    "CI_CONTAINER_MODES",
    "CI_MEMORY_LIMITS",
    "build_code_interpreter_attachment_hints",
    "infer_code_interpreter_policy",
    "normalize_code_interpreter_policy",
    "should_infer_code_interpreter_policy",
]
