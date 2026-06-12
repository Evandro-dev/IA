from __future__ import annotations

from typing import Any, Dict, List, Optional

from app.api.openai.tools.web_search import SEARCH_CONTEXT_SIZES
from app.core.settings import settings

from ..policies import decide_web_search_policy, normalize_text
from ..policies.modeling.learning import record_policy_decision


def _normalize_policy(data: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    data = data or {}

    raw_size = str(data.get("search_context_size") or "").strip().lower()
    search_context_size = raw_size if raw_size in SEARCH_CONTEXT_SIZES else "medium"

    try:
        confidence = float(data.get("confidence", 0.0))
    except Exception:
        confidence = 0.0
    confidence = max(0.0, min(1.0, confidence))

    allowed_domains = [
        str(item or "").strip().lower()
        for item in (data.get("allowed_domains") or [])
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


def normalize_web_search_policy(data: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    return _normalize_policy(data)


def extract_search_policy_text(blocks: Optional[List[Dict[str, Any]]]) -> str:
    if not blocks:
        return ""

    parts: List[str] = []
    for block in blocks:
        if not isinstance(block, dict):
            continue
        block_type = str(block.get("type") or "").strip().lower()
        if block_type in {"input_text", "text"}:
            text = normalize_text(block.get("text"))
            if text:
                parts.append(text)
    return "\n".join(parts).strip()


def should_infer_web_search_policy(
    *,
    web_search_enabled: bool,
    allowed_tools: Optional[List[str]] = None,
    search_context_size: Optional[str] = None,
    user_text: Optional[str] = None,
    context_text: Optional[str] = None,
) -> bool:
    if not getattr(settings, "OPENAI_ENABLE_WEB_SEARCH_POLICY", True):
        return False
    if not web_search_enabled:
        return False

    normalized_allowed = {
        ("web_search" if str(item or "").strip().lower().startswith("web_search") else str(item or "").strip().lower())
        for item in (allowed_tools or [])
        if str(item or "").strip()
    }
    if normalized_allowed and "web_search" not in normalized_allowed:
        return False

    if search_context_size and str(search_context_size).strip().lower() in SEARCH_CONTEXT_SIZES:
        return True

    return bool(normalize_text(user_text) or normalize_text(context_text))


async def infer_web_search_policy(
    client,
    *,
    user_text: Optional[str] = None,
    context_text: Optional[str] = None,
    model: Optional[str] = None,
) -> Dict[str, Any]:
    del client, model

    if not normalize_text(user_text) and not normalize_text(context_text):
        return _normalize_policy(None)

    policy = _normalize_policy(
        decide_web_search_policy(
            user_text=user_text,
            context_text=context_text,
        )
    )
    record_policy_decision(
        kind="web",
        text=user_text,
        decision=policy,
        enabled=bool(getattr(settings, "OPENAI_ENABLE_POLICY_TELEMETRY", False)),
        include_text=bool(getattr(settings, "OPENAI_POLICY_TELEMETRY_INCLUDE_TEXT", False)),
        text_limit=int(getattr(settings, "OPENAI_POLICY_TELEMETRY_TEXT_LIMIT", 500) or 0),
    )
    return policy


__all__ = [
    "extract_search_policy_text",
    "infer_web_search_policy",
    "normalize_web_search_policy",
    "should_infer_web_search_policy",
]
