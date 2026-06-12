"""
GET endpoint para recuperar informações de um container específico.
OpenAI: GET /v1/containers/{container_id}
"""
from typing import Any, Dict

from fastapi import APIRouter, HTTPException, Path

from ...client import openai_containers_client

router = APIRouter()


@router.get(
    "/containers/{container_id}",
    summary="Retrieve a container",
    description="Retrieves a specific container by its ID (OpenAI Containers API).",
    response_description="The container object",
    tags=["containers"],
)
async def retrieve_container(
    container_id: str = Path(
        ...,
        description="ID of the container to retrieve",
        examples=["cntr_682dfebaacac8198bbfe9c2474fb6f4a085685cbe3cb5863"],
    )
) -> Dict[str, Any]:
    """Retrieve a container."""
    try:
        return await openai_containers_client.retrieve_container(container_id)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving container from OpenAI: {str(e)}")