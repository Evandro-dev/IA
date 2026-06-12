"""
DELETE endpoint para remover um container da OpenAI.
OpenAI: DELETE /v1/containers/{container_id}
"""
from typing import Any, Dict

from fastapi import APIRouter, HTTPException, Path

from ...client import openai_containers_client

router = APIRouter()


@router.delete(
    "/containers/{container_id}",
    summary="Delete a container",
    description="Deletes a specific container by its ID (OpenAI Containers API).",
    response_description="Deletion status with deleted container ID",
    tags=["containers"],
)
async def delete_container(
    container_id: str = Path(
        ...,
        description="The ID of the container to delete",
        examples=["cntr_682dfebaacac8198bbfe9c2474fb6f4a085685cbe3cb5863"],
    )
) -> Dict[str, Any]:
    """Delete a container."""
    try:
        return await openai_containers_client.delete_container(container_id)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting container from OpenAI: {str(e)}")