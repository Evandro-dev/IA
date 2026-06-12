# app/api/routes/containers_APIs/containers_files_API/DELETE/delete_a_container_file/delete_a_container_file.py
"""
DELETE endpoint para remover um arquivo de um container.
Documentação OpenAI: https://api.openai.com/v1/containers/{container_id}/files/{file_id}
"""
from typing import Dict, Any
from fastapi import APIRouter, Path, HTTPException
from ...client import openai_container_files_client

router = APIRouter()

@router.delete("/containers/{container_id}/files/{file_id}",
               summary="Delete a container file",
               description="Deletes a specific file from a container (OpenAI API).",
               response_description="Deletion status with deleted container file ID",
               tags=["container_files"])
async def delete_container_file(
    container_id: str = Path(..., description="The ID of the container",
                           examples=["cntr_682dfebaacac8198bbfe9c2474fb6f4a085685cbe3cb5863"]),
    file_id: str = Path(..., description="The ID of the file to delete",
                      examples=["cfile_682e0e8a43c88191a7978f477a09bdf5"])
) -> Dict[str, Any]:
    """
    Delete a container file.
    
    Deletes a specific file from a container by its ID.
    
    Args:
        container_id (str): The ID of the container (required)
        file_id (str): The ID of the file to delete (required)
    
    Returns:
        Dict[str, Any]: Deletion status with structure:
            - id: The ID of the deleted container file
            - object: "container.file.deleted"
            - deleted: true
    
    Raises:
        HTTPException: If the file is not found or there's an API error
    
    Example:
        DELETE /containers/cntr_123/files/cfile_456
    
    Example Response:
        {
            "id": "cfile_682e0e8a43c88191a7978f477a09bdf5",
            "object": "container.file.deleted",
            "deleted": true
        }
    """
    try:
        return await openai_container_files_client.delete_container_file(
            container_id=container_id,
            file_id=file_id
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error deleting container file from OpenAI: {str(e)}"
        )