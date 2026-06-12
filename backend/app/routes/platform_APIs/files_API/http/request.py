from __future__ import annotations

import json
from typing import Any, Dict, Optional

import aiohttp


def estimate_data_size(
    *,
    json_data: Optional[Dict[str, Any]] = None,
    files: Optional[Dict[str, Any]] = None,
) -> Optional[int]:
    if json_data:
        return len(json.dumps(json_data))
    if not files:
        return None

    total = 0
    for field_value in files.values():
        if isinstance(field_value, tuple) and len(field_value) >= 2:
            content = field_value[1]
            if hasattr(content, "__len__"):
                total += len(content)
    return total


def infer_operation(
    *,
    method: str,
    endpoint: str,
    files: Optional[Dict[str, Any]],
    params: Optional[Dict[str, Any]],
    operation: Optional[str],
) -> str:
    if operation and operation != "unknown":
        return operation
    if "delete" in method.lower():
        return "delete"
    if "upload" in endpoint or (files and "file" in files):
        return "upload"
    if "content" in endpoint:
        return "download"
    if "list" in endpoint or params:
        return "list"
    return "unknown"


def build_form_data(files: Dict[str, Any]) -> aiohttp.FormData:
    form_data = aiohttp.FormData()
    for field_name, field_value in files.items():
        if isinstance(field_value, tuple) and len(field_value) == 3:
            filename, content, content_type = field_value
            form_data.add_field(
                field_name,
                content,
                filename=filename,
                content_type=content_type,
            )
        elif isinstance(field_value, dict):
            for sub_key, sub_value in field_value.items():
                form_data.add_field(f"{field_name}[{sub_key}]", str(sub_value))
        else:
            form_data.add_field(field_name, str(field_value))
    return form_data


__all__ = ["build_form_data", "estimate_data_size", "infer_operation"]
