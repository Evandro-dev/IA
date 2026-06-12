"""
GET endpoint para listar arquivos de um container.
OpenAI: GET /v1/containers/{container_id}/files
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, HTTPException, Path, Query

from ...client import openai_container_files_client

router = APIRouter()

_ALLOWED_ORDER = {"asc", "desc"}


@router.get(
    "/containers/{container_id}/files",
    summary="List container files",
    description="Lists files in a container with pagination (OpenAI Containers Files API).",
    response_description="Paginated list of container file objects",
    tags=["container_files"],
)
async def list_container_files(
    container_id: str = Path(
        ...,
        description="The ID of the container to list files from",
        examples=["cntr_682e0e7318108198aa783fd921ff305e08e78805b9fdbb04"],
    ),
    limit: int = Query(20, ge=1, le=100, description="Limit on the number of objects to be returned (1-100)"),
    order: str = Query("desc", description="Sort order by created_at: 'asc' or 'desc'"),
    after: Optional[str] = Query(
        None,
        description=(
            "Cursor for pagination: after is an object ID that defines your place in the list"
        ),
    ),
) -> Dict[str, Any]:
    try:
        if order not in _ALLOWED_ORDER:
            raise HTTPException(status_code=422, detail="order inválido. Use 'asc' ou 'desc'.")

        return await openai_container_files_client.list_container_files(
            container_id=container_id,
            limit=limit,
            order=order,
            after=after,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error listing container files from OpenAI: {str(e)}")