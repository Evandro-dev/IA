from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

_POLICY_FILE = Path(__file__).resolve()
_BACKEND_ROOT = _POLICY_FILE.parents[3]
_DEFAULT_POLICY_DATA_DIR = Path("data") / "policy"
VALID_POLICY_LABELS = {
    "web": {"web_high", "web_medium", "web_low"},
    "ci": {"ci_medium", "ci_heavy", "ci_very_heavy", "ci_continue", "ci_reset", "ci_none"},
}


def _policy_data_dir() -> Path:
    from app.core.config import settings

    raw = settings.OPENAI_POLICY_DATA_DIR
    path = Path(raw) if raw else _DEFAULT_POLICY_DATA_DIR
    if path.is_absolute():
        return path
    return _BACKEND_ROOT / path


def _jsonl_path(name: str, data_dir: Path | None = None) -> Path:
    return (data_dir or _policy_data_dir()) / name


def _append_jsonl(path: Path, payload: dict[str, Any]) -> bool:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, ensure_ascii=True, sort_keys=True) + "\n")
    except OSError:
        return False
    return True


def record_policy_decision(
    *,
    kind: str,
    text: str | None,
    decision: dict[str, Any],
    enabled: bool = False,
    data_dir: Path | None = None,
    include_text: bool = False,
    text_limit: int = 500,
) -> None:
    if not enabled:
        return

    raw_text = str(text or "")
    text_limit = max(0, min(int(text_limit or 0), 5000))
    text_payload = raw_text[:text_limit] if include_text else ""
    text_hash = hashlib.sha256(raw_text.encode("utf-8")).hexdigest() if raw_text else ""

    _append_jsonl(
        _jsonl_path("decisions.jsonl", data_dir=data_dir),
        {
            "created_at": datetime.now(UTC).isoformat(),
            "kind": str(kind or "").strip(),
            "text": text_payload,
            "text_hash": text_hash,
            "decision": dict(decision or {}),
        },
    )


def record_policy_feedback(
    *,
    kind: str,
    label: str,
    text: str,
    enabled: bool = True,
    data_dir: Path | None = None,
) -> bool:
    if not enabled:
        return False

    normalized_kind = str(kind or "").strip()
    normalized_label = str(label or "").strip()
    normalized_text = str(text or "").strip()
    if normalized_label not in VALID_POLICY_LABELS.get(normalized_kind, set()):
        return False
    if not normalized_text:
        return False

    accepted = _append_jsonl(
        _jsonl_path("feedback.jsonl", data_dir=data_dir),
        {
            "created_at": datetime.now(UTC).isoformat(),
            "kind": normalized_kind,
            "label": normalized_label,
            "text": normalized_text,
        },
    )
    return accepted


def feedback_revision() -> int:
    try:
        return _jsonl_path("feedback.jsonl").stat().st_mtime_ns
    except OSError:
        return 0


def load_feedback_examples() -> tuple[tuple[str, str, str], ...]:
    path = _jsonl_path("feedback.jsonl")
    if not path.exists():
        return ()

    examples: list[tuple[str, str, str]] = []
    try:
        from collections import deque

        with path.open(encoding="utf-8") as file:
            lines = deque(file, maxlen=2000)
    except OSError:
        return ()

    for line in lines:
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        kind = str(item.get("kind") or "").strip()
        label = str(item.get("label") or "").strip()
        text = str(item.get("text") or "").strip()
        if label in VALID_POLICY_LABELS.get(kind, set()) and text:
            examples.append((kind, label, text))

    return tuple(examples)


__all__ = [
    "VALID_POLICY_LABELS",
    "load_feedback_examples",
    "record_policy_decision",
    "record_policy_feedback",
]
