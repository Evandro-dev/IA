from __future__ import annotations

import os
import re
from typing import Any

from .annotations import extract_output_text
from .serializers import clean_text

_SANDBOX_PATH_RE = re.compile(r"(?:sandbox:)?(/mnt/data/[^\s'\"`\])]+)")


def generated_artifact_key(
    *,
    container_id: Any = None,
    filename: Any = None,
    sandbox_path: Any = None,
    file_id: Any = None,
) -> str:
    normalized_container_id = clean_text(container_id).lower()
    normalized_filename = clean_text(filename).lower()
    normalized_path = clean_text(sandbox_path).lower()
    normalized_file_id = clean_text(file_id).lower()

    if normalized_container_id and normalized_filename:
        return f"artifact:{normalized_container_id}:{normalized_filename}"
    if normalized_container_id and normalized_path:
        return f"artifact:{normalized_container_id}:{normalized_path}"
    if normalized_file_id:
        return f"artifact:file:{normalized_file_id}"
    if normalized_filename:
        return f"artifact:filename:{normalized_filename}"
    return ""


def artifact_key_from_entry(entry: dict[str, Any]) -> str:
    filename = entry.get("filename")
    if not filename and not entry.get("file_id"):
        filename = entry.get("label")

    return generated_artifact_key(
        container_id=entry.get("container_id"),
        filename=filename,
        sandbox_path=entry.get("sandbox_path") or entry.get("url"),
        file_id=entry.get("file_id"),
    )


def merge_generated_artifact(existing: dict[str, Any], incoming: dict[str, Any]) -> dict[str, Any]:
    merged = dict(existing)
    for key, value in incoming.items():
        if value in (None, "", [], {}):
            continue
        if key == "origins":
            existing_origins = merged.get("origins") or []
            if not isinstance(existing_origins, list):
                existing_origins = [existing_origins]
            incoming_origins = value if isinstance(value, list) else [value]
            merged["origins"] = list(dict.fromkeys([*existing_origins, *incoming_origins]))
            continue
        if merged.get(key) in (None, "", [], {}):
            merged[key] = value
            continue
        if key in {"url", "sandbox_path"} and "sandbox:" in str(value):
            merged[key] = value
    return merged


def extract_sandbox_paths(value: Any) -> list[str]:
    text = str(value or "")
    if not text:
        return []

    seen = set()
    matches: list[str] = []
    for match in _SANDBOX_PATH_RE.findall(text):
        path = str(match or "").strip().rstrip(".,;:")
        if not path or path in seen:
            continue
        seen.add(path)
        matches.append(path)
    return matches


def has_code_interpreter_signal(
    output_items: list[dict[str, Any]],
    annotations: list[dict[str, Any]],
) -> bool:
    for item in output_items:
        if not isinstance(item, dict):
            continue
        item_type = clean_text(item.get("type")).lower()
        if "code_interpreter" in item_type:
            return True

    for annotation in annotations:
        if not isinstance(annotation, dict):
            continue
        ann_type = clean_text(annotation.get("type")).lower()
        if ann_type == "container_file_citation" and (
            clean_text(annotation.get("container_id")) or clean_text(annotation.get("file_id"))
        ):
            return True
        if ann_type == "file_path" and clean_text(annotation.get("file_id")):
            return True

    return False


def collect_generated_artifacts(
    output_items: list[dict[str, Any]],
    annotations: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    if not has_code_interpreter_signal(output_items, annotations):
        return []

    artifacts: list[dict[str, Any]] = []
    seen = set()
    latest_container_id = None

    for item in output_items:
        if not isinstance(item, dict):
            continue
        item_type = str(item.get("type") or "").strip().lower()
        if "code_interpreter" in item_type:
            container_id = str(item.get("container_id") or "").strip()
            if container_id:
                latest_container_id = container_id
            continue

        if item_type != "message":
            continue

        content = item.get("content") or []
        if not isinstance(content, list):
            continue

        for block in content:
            if not isinstance(block, dict):
                continue
            if str(block.get("type") or "").strip() != "output_text":
                continue
            if not latest_container_id:
                continue
            for path in extract_sandbox_paths(extract_output_text(block)):
                filename = os.path.basename(path)
                key = (latest_container_id or "", path)
                if key in seen:
                    continue
                seen.add(key)
                artifacts.append(
                    {
                        "id": generated_artifact_key(
                            container_id=latest_container_id,
                            filename=filename,
                            sandbox_path=path,
                        )
                        or f"artifact:{latest_container_id or 'container'}:{filename or path}",
                        "type": "generated_file",
                        "label": filename or path,
                        "filename": filename or None,
                        "url": f"sandbox:{path}",
                        "sandbox_path": path,
                        "container_id": latest_container_id or None,
                        "file_id": None,
                        "snippet": "Arquivo gerado pelo Code Interpreter.",
                        "origins": ["code_interpreter"],
                    }
                )

    bucket: dict[str, dict[str, Any]] = {}
    ordered_ids: list[str] = []
    for artifact in artifacts:
        artifact_id = artifact_key_from_entry(artifact) or clean_text(artifact.get("id"))
        if not artifact_id:
            continue
        artifact["id"] = artifact_id
        existing = bucket.get(artifact_id)
        if not existing:
            bucket[artifact_id] = artifact
            ordered_ids.append(artifact_id)
            continue
        bucket[artifact_id] = merge_generated_artifact(existing, artifact)

    for annotation in annotations:
        if not isinstance(annotation, dict):
            continue
        ann_type = clean_text(annotation.get("type")).lower()
        if ann_type not in {"container_file_citation", "file_path"}:
            continue

        artifact_id = generated_artifact_key(
            container_id=annotation.get("container_id"),
            filename=annotation.get("filename"),
            file_id=annotation.get("file_id"),
        )
        if not artifact_id:
            continue

        artifact_entry = {
            "id": artifact_id,
            "type": "generated_file",
            "label": clean_text(annotation.get("filename"))
            or clean_text(annotation.get("file_id"))
            or "Arquivo gerado",
            "filename": clean_text(annotation.get("filename")) or None,
            "file_id": clean_text(annotation.get("file_id")) or None,
            "container_id": clean_text(annotation.get("container_id")) or None,
            "snippet": annotation.get("context_snippet") or "Arquivo gerado pelo Code Interpreter.",
            "origins": ["code_interpreter", "annotation"],
        }

        existing = bucket.get(artifact_id)
        if not existing:
            bucket[artifact_id] = artifact_entry
            ordered_ids.append(artifact_id)
            continue

        bucket[artifact_id] = merge_generated_artifact(existing, artifact_entry)

    return [bucket[artifact_id] for artifact_id in ordered_ids]


def filter_sources_against_generated_artifacts(
    sources: list[dict[str, Any]],
    generated_artifacts: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    if not sources or not generated_artifacts:
        return sources

    generated_keys = {
        key
        for artifact in generated_artifacts
        for key in [artifact_key_from_entry(artifact)]
        if key
    }
    if not generated_keys:
        return sources

    filtered: list[dict[str, Any]] = []
    for source in sources:
        if not isinstance(source, dict):
            continue
        source_key = artifact_key_from_entry(source)
        if source_key and source_key in generated_keys:
            continue
        filtered.append(source)

    return filtered


__all__ = [
    "artifact_key_from_entry",
    "collect_generated_artifacts",
    "extract_sandbox_paths",
    "filter_sources_against_generated_artifacts",
    "generated_artifact_key",
    "has_code_interpreter_signal",
    "merge_generated_artifact",
]
