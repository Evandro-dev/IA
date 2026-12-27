from __future__ import annotations

from typing import Any

SEARCH_CONTEXT_SIZES = {"low", "medium", "high"}
from app.policies import normalize_text


def _normalize_policy(data: dict[str, Any] | None) -> dict[str, Any]:
    data = data or {}
    raw_size = str(data.get("search_context_size") or "").strip().lower()
    search_context_size = raw_size if raw_size in SEARCH_CONTEXT_SIZES else "medium"
    try:
        confidence = float(data.get("confidence", 0.0))
    except (ValueError, TypeError, OverflowError):
        confidence = 0.0
    confidence = max(0.0, min(1.0, confidence))
    allowed_domains = [
        str(item or "").strip().lower()
        for item in data.get("allowed_domains") or []
        if str(item or "").strip()
    ][:4]
    if confidence < 0.7:
        allowed_domains = []
    return {
        "search_context_size": search_context_size,
        "allowed_domains": list(dict.fromkeys(allowed_domains)),
        "confidence": confidence,
        "reason": normalize_text(data.get("reason")),
    }


def normalize_web_search_policy(data: dict[str, Any] | None) -> dict[str, Any]:
    return _normalize_policy(data)
