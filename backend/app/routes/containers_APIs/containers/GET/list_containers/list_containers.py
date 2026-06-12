"""
GET endpoint para listar containers da OpenAI.
OpenAI: GET /v1/containers
"""
from typing import Any, Dict, Optional

from fastapi import APIRouter, HTTPException, Query

from ...client import openai_containers_client

router = APIRouter()


@router.get(
    "/containers",
    summary="List containers",
    description="Lists containers with pagination (OpenAI Containers API).",
    response_description="Paginated list of container objects",
    tags=["containers"],
)
async def list_containers(
    limit: int = Query(20, ge=1, le=100, description="Limit on the number of objects to be returned (1-100)"),
    order: str = Query("desc", description="Sort order by created_at: 'asc' or 'desc'"),
    after: Optional[str] = Query(
        None,
        description="Cursor for pagination: after is an object ID that defines your place in the list",
    ),
    name: Optional[str] = Query(None, description="Filter results by container name"),
) -> Dict[str, Any]:
    """List containers."""
    try:
        return await openai_containers_client.list_containers(
            limit=limit,
            order=order,
            after=after,
            name=name,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error listing containers from OpenAI: {str(e)}")