from __future__ import annotations

from typing import Any

from app.policies import normalize_text

CI_MEMORY_LIMITS = {"1g", "4g", "16g", "64g"}
CI_CONTAINER_MODES = {"auto", "explicit"}
_ATTACHMENT_HINT_LIMIT = 6


def _normalize_memory_limit(value: Any) -> str:
    raw = str(value or "").strip().lower()
    return raw if raw in CI_MEMORY_LIMITS else "1g"


def _normalize_container_mode(value: Any) -> str:
    raw = str(value or "").strip().lower()
    return raw if raw in CI_CONTAINER_MODES else "auto"


def _normalize_policy(data: dict[str, Any] | None) -> dict[str, Any]:
    data = data or {}
    try:
        confidence = float(data.get("confidence", 0.0))
    except (ValueError, TypeError, OverflowError):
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


def normalize_code_interpreter_policy(data: dict[str, Any] | None) -> dict[str, Any]:
    return _normalize_policy(data)
