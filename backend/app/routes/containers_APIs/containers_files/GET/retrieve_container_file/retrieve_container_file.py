# app/api/routes/containers_APIs/containers_files_API/GET/retrieve_container_file/retrieve_container_file.py
"""
GET endpoint para recuperar informações de um arquivo específico de um container.
Documentação OpenAI: https://api.openai.com/v1/containers/{container_id}/files/{file_id}
"""
from typing import Dict, Any
from fastapi import APIRouter, Path, HTTPException
from ...client import openai_container_files_client

router = APIRouter()

@router.get("/containers/{container_id}/files/{file_id}",
            summary="Retrieve a container file",
            description="Retrieves a specific file from a container (OpenAI API).",
            response_description="The container file object",
            tags=["container_files"])
async def retrieve_container_file(
    container_id: str = Path(..., description="The ID of the container",
                           examples=["cntr_682e0e7318108198aa783fd921ff305e08e78805b9fdbb04"]),
    file_id: str = Path(..., description="The ID of the file to retrieve",
                      examples=["cfile_682e0e8a43c88191a7978f477a09bdf5"])
) -> Dict[str, Any]:
    """
    Retrieve a container file.
    
    Retrieves a specific file from a container by its ID.
    
    Args:
        container_id (str): The ID of the container (required)
        file_id (str): The ID of the file to retrieve (required)
    
    Returns:
        Dict[str, Any]: The container file object with:
            - id: Unique identifier for the file (cfile_...)
            - object: "container.file"
            - created_at: Unix timestamp when the file was created
            - bytes: Size of the file in bytes
            - container_id: The container this file belongs to
            - path: Path of the file in the container
            - source: Source of the file (e.g., "user")
    
    Raises:
        HTTPException: If the file is not found or there's an API error
    
    Example:
        GET /containers/cntr_123/files/cfile_456
    
    Example Response:
        {
            "id": "cfile_682e0e8a43c88191a7978f477a09bdf5",
            "object": "container.file",
            "created_at": 1747848842,
            "bytes": 880,
            "container_id": "cntr_682e0e7318108198aa783fd921ff305e08e78805b9fdbb04",
            "path": "/mnt/data/88e12fa445d32636f190a0b33daed6cb-tsconfig.json",
            "source": "user"
        }
    """
    try:
        return await openai_container_files_client.retrieve_container_file(
            container_id=container_id,
            file_id=file_id
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving container file from OpenAI: {str(e)}"
        )