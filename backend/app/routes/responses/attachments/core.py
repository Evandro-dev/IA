from __future__ import annotations

import os
from typing import Dict, List, Tuple

from ..shared import IMAGE_EXTS


async def retrieve_filename(client, file_id: str) -> str:
    try:
        fobj = await client.files.retrieve(file_id)
        return str(getattr(fobj, "filename", None) or getattr(fobj, "name", "") or "")
    except Exception:
        return ""


def resolve_extension(name: str) -> str:
    lowered = name.lower()
    if "." in lowered:
        if lowered.endswith("dockerfile"):
            return ".dockerfile"
        base = os.path.basename(lowered)
        if base == "dockerfile":
            return ".dockerfile"
    return os.path.splitext(lowered)[1]


async def split_input_files(
    client,
    file_ids: List[str],
) -> Tuple[List[str], List[str], Dict[str, str]]:
    image_ids: List[str] = []
    input_file_ids: List[str] = []
    names: Dict[str, str] = {}

    for file_id in file_ids:
        name = await retrieve_filename(client, file_id)
        names[file_id] = name
        if resolve_extension(name) in IMAGE_EXTS:
            image_ids.append(file_id)
            continue
        input_file_ids.append(file_id)

    return image_ids, input_file_ids, names


def build_content_blocks(raw_text: str, image_ids: List[str], input_file_ids: List[str]) -> List[dict]:
    blocks: List[dict] = []
    text = str(raw_text or "").strip()

    if text:
        blocks.append({"type": "input_text", "text": text})

    for file_id in image_ids:
        blocks.append({"type": "input_image", "detail": "auto", "file_id": file_id})

    for file_id in input_file_ids:
        blocks.append({"type": "input_file", "file_id": file_id})

    if not blocks:
        blocks.append({"type": "input_text", "text": " "})

    return blocks


__all__ = ["retrieve_filename", "resolve_extension", "split_input_files", "build_content_blocks"]
