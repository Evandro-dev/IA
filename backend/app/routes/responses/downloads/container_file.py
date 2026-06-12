from __future__ import annotations

import mimetypes
import os
from typing import Any, Dict, Optional
from urllib.parse import urlparse

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response

from ...containers_APIs.containers_files.client import openai_container_files_client

router = APIRouter(prefix="/api/ai", tags=["ai"])


def _normalize_container_path(raw_value: str) -> str:
    value = str(raw_value or "").strip()
    if not value:
        raise HTTPException(status_code=422, detail="path e obrigatorio.")

    if value.startswith("sandbox:"):
        parsed = urlparse(value)
        value = parsed.path or ""

    value = value.strip()
    if not value.startswith("/"):
        value = f"/{value}"

    return value


async def _find_container_file_by_path(container_id: str, target_path: str) -> Optional[Dict[str, Any]]:
    cursor: Optional[str] = None
    basename = os.path.basename(target_path)

    for _ in range(10):
        response = await openai_container_files_client.list_container_files(
            container_id=container_id,
            limit=100,
            order="desc",
            after=cursor,
        )
        items = response.get("data") or []
        if not isinstance(items, list):
            items = []

        fallback_match: Optional[Dict[str, Any]] = None
        for item in items:
            if not isinstance(item, dict):
                continue

            item_path = str(item.get("path") or "").strip()
            if item_path == target_path:
                return item
            if not fallback_match and basename and os.path.basename(item_path) == basename:
                fallback_match = item

        if fallback_match:
            return fallback_match

        cursor = str(response.get("last_id") or "").strip() or None
        has_more = bool(response.get("has_more"))
        if not has_more or not cursor:
            break

    return None


@router.get(
    "/container-file-download",
    summary="Download a generated Code Interpreter file by container path",
    response_description="Binary file content",
)
async def download_container_file(
    container_id: str = Query(..., description="Code Interpreter container id"),
    path: Optional[str] = Query(
        None,
        description="Container path like /mnt/data/file.xlsx or sandbox:/mnt/data/file.xlsx",
    ),
    file_id: Optional[str] = Query(None, description="Optional container file id (cfile_...)"),
    filename: Optional[str] = Query(None, description="Optional download filename override"),
    disposition: str = Query("attachment", description="attachment ou inline"),
) -> Response:
    normalized_container_id = str(container_id or "").strip()
    if not normalized_container_id:
        raise HTTPException(status_code=422, detail="container_id e obrigatorio.")

    normalized_file_id = str(file_id or "").strip() or None
    normalized_path = _normalize_container_path(path) if path else None

    item: Optional[Dict[str, Any]] = None
    container_file_id: Optional[str] = None
    if normalized_file_id:
        container_file_id = normalized_file_id
        try:
            item = await openai_container_files_client.retrieve_container_file(
                container_id=normalized_container_id,
                file_id=container_file_id,
            )
        except Exception:
            item = None
    elif normalized_path:
        item = await _find_container_file_by_path(normalized_container_id, normalized_path)
        if not item:
            raise HTTPException(status_code=404, detail="Arquivo nao encontrado no container.")
        container_file_id = str(item.get("id") or "").strip() or None
    else:
        raise HTTPException(status_code=422, detail="Envie path ou file_id.")

    if not container_file_id:
        raise HTTPException(status_code=502, detail="Container file sem id retornado pela OpenAI.")

    content = await openai_container_files_client.retrieve_container_file_content(
        container_id=normalized_container_id,
        file_id=container_file_id,
    )

    item_path = str((item or {}).get("path") or normalized_path or "").strip()
    download_name = str(filename or "").strip() or os.path.basename(item_path) or container_file_id
    guessed_type, _ = mimetypes.guess_type(download_name or item_path or "")
    media_type = guessed_type or "application/octet-stream"
    normalized_disposition = "inline" if str(disposition or "").strip().lower() == "inline" else "attachment"
    return Response(
        content=content,
        media_type=media_type,
        headers={
            "Content-Disposition": f'{normalized_disposition}; filename="{download_name}"',
            "X-Container-ID": normalized_container_id,
            "X-Container-Path": item_path,
            "X-Container-File-ID": container_file_id,
        },
    )


__all__ = ["router"]
