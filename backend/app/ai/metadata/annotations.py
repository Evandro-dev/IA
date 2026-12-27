from __future__ import annotations

from typing import Any


def trim_preview(value: Any, limit: int = 220) -> str | None:
    if value is None:
        return None

    if isinstance(value, str):
        text = " ".join(value.split())
        if not text:
            return None
        return text[:limit].rstrip() + ("..." if len(text) > limit else "")

    if isinstance(value, list):
        parts = [trim_preview(item, limit=limit) for item in value]
        joined = " ".join(part for part in parts if part)
        return trim_preview(joined, limit=limit)

    if isinstance(value, dict):
        for key in (
            "text",
            "snippet",
            "content",
            "quote",
            "excerpt",
            "description",
            "summary",
            "context_snippet",
        ):
            preview = trim_preview(value.get(key), limit=limit)
            if preview:
                return preview
        return None

    return trim_preview(str(value), limit=limit)


def extract_output_text(block: dict[str, Any]) -> str:
    for key in ("text", "value", "content"):
        value = block.get(key)
        if isinstance(value, str):
            return value
        if isinstance(value, dict):
            for nested_key in ("text", "value", "content"):
                nested_value = value.get(nested_key)
                if isinstance(nested_value, str):
                    return nested_value
    return ""


def annotation_context_snippet(
    text: str,
    start_index: Any,
    end_index: Any,
    *,
    radius: int = 90,
    limit: int = 220,
) -> str | None:
    raw_text = str(text or "")
    if not raw_text.strip():
        return None

    try:
        start = int(start_index)
        end = int(end_index)
    except (TypeError, ValueError):
        start = -1
        end = -1

    if start < 0 or end <= start or start >= len(raw_text):
        return trim_preview(raw_text, limit=limit)

    left = max(0, start - radius)
    right = min(len(raw_text), end + radius)
    snippet = raw_text[left:right].strip()
    if left > 0:
        snippet = f"...{snippet}"
    if right < len(raw_text):
        snippet = f"{snippet}..."
    return trim_preview(snippet, limit=limit)


def collect_annotations(output_items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    annotations: list[dict[str, Any]] = []

    for item in output_items:
        if not isinstance(item, dict):
            continue
        if item.get("type") != "message":
            continue

        content = item.get("content") or []
        if not isinstance(content, list):
            continue

        for block in content:
            if not isinstance(block, dict):
                continue
            if block.get("type") != "output_text":
                continue
            block_text = extract_output_text(block)
            for annotation in block.get("annotations") or []:
                if isinstance(annotation, dict):
                    enriched = dict(annotation)
                    context_snippet = annotation_context_snippet(
                        block_text,
                        enriched.get("start_index"),
                        enriched.get("end_index"),
                    )
                    if context_snippet:
                        enriched.setdefault("context_snippet", context_snippet)
                    annotations.append(enriched)

    return annotations


def _dedup_key_value(value: Any) -> Any:
    if isinstance(value, (dict, list, set, tuple)):
        return repr(value)
    return value


def dedup_annotations(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen = set()
    deduped: list[dict[str, Any]] = []

    for annotation in items:
        if not isinstance(annotation, dict):
            continue
        key = (
            str(annotation.get("type") or ""),
            str(annotation.get("url") or ""),
            str(annotation.get("file_id") or ""),
            str(annotation.get("filename") or ""),
            _dedup_key_value(annotation.get("start_index")),
            _dedup_key_value(annotation.get("end_index")),
            _dedup_key_value(annotation.get("annotation_index")),
            _dedup_key_value(annotation.get("content_index")),
            _dedup_key_value(annotation.get("item_id")),
        )
        if key in seen:
            continue
        seen.add(key)
        deduped.append(annotation)

    return deduped


def enrich_annotations_from_stream_text(
    annotations: list[dict[str, Any]],
    stream_text: str | None,
) -> list[dict[str, Any]]:
    if not stream_text:
        return annotations

    enriched_items: list[dict[str, Any]] = []
    for annotation in annotations:
        if not isinstance(annotation, dict):
            continue

        enriched = dict(annotation)
        if not enriched.get("context_snippet"):
            context_snippet = annotation_context_snippet(
                stream_text,
                enriched.get("start_index"),
                enriched.get("end_index"),
            )
            if context_snippet:
                enriched["context_snippet"] = context_snippet

        enriched_items.append(enriched)

    return enriched_items


__all__ = [
    "annotation_context_snippet",
    "collect_annotations",
    "dedup_annotations",
    "enrich_annotations_from_stream_text",
    "extract_output_text",
    "trim_preview",
]
