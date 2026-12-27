from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from ..shared.types import AttachmentProfile


def normalize_attachment_hint(data: Any) -> dict[str, Any] | None:
    if not isinstance(data, dict):
        return None

    file_id = str(data.get("file_id") or "").strip()
    filename = str(data.get("filename") or "").strip()
    extension = str(data.get("extension") or "").strip().lower()
    try:
        size_bytes = int(data.get("bytes")) if data.get("bytes") is not None else 0
    except (ValueError, TypeError, OverflowError):
        size_bytes = 0

    if not (file_id or filename):
        return None

    return {
        "file_id": file_id or None,
        "filename": filename or None,
        "extension": extension or None,
        "bytes": max(0, size_bytes),
    }


def attachment_profile(
    attachment_hints: Sequence[dict[str, Any]] | None,
) -> AttachmentProfile:
    hints = [
        hint
        for hint in (normalize_attachment_hint(item) for item in (attachment_hints or []))
        if hint
    ]
    sizes = [int(hint.get("bytes") or 0) for hint in hints]
    extensions = tuple(
        sorted(
            {
                str(hint.get("extension") or "").strip().lower()
                for hint in hints
                if str(hint.get("extension") or "").strip()
            }
        )
    )
    return AttachmentProfile(
        count=len(hints),
        total_bytes=sum(sizes),
        max_bytes=max(sizes or [0]),
        extensions=extensions,
    )


__all__ = ["attachment_profile", "normalize_attachment_hint"]
