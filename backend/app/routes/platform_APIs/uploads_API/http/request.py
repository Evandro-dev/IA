from __future__ import annotations

import json
from typing import Any, Dict, Optional

import aiohttp


def build_url(base_url: str, endpoint: str = "") -> str:
    return f"{base_url}/{endpoint.lstrip('/')}" if endpoint else base_url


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
    for file_data in files.values():
        if isinstance(file_data, tuple) and len(file_data) >= 2:
            content = file_data[1]
            if hasattr(content, "__len__"):
                total += len(content)
    return total


def build_form_data(files: Dict[str, Any]) -> aiohttp.FormData:
    form_data = aiohttp.FormData()
    for field_name, file_data in files.items():
        if isinstance(file_data, tuple) and len(file_data) == 3:
            filename, content, content_type = file_data
            form_data.add_field(
                field_name,
                content,
                filename=filename,
                content_type=content_type,
            )
        elif isinstance(file_data, dict):
            for sub_key, sub_value in file_data.items():
                form_data.add_field(f"{field_name}[{sub_key}]", str(sub_value))
        else:
            form_data.add_field(field_name, str(file_data))
    return form_data


__all__ = ["build_form_data", "build_url", "estimate_data_size"]
