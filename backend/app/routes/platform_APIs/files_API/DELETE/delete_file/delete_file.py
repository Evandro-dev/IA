"""
Rota DELETE para exclusão de um arquivo na OpenAI.
"""
from fastapi import APIRouter, HTTPException, Path
from typing import Dict, Any
from ...client import openai_files_client
from .....telemetry.backend import BackendTelemetry

router = APIRouter()

@router.delete("/files/{file_id}",
             summary="Delete a file",
             response_description="Deletion status",
             tags=["files"])
async def delete_file(
    file_id: str = Path(..., description="The ID of the file to use for this request")
) -> Dict[str, Any]:
    """
    Delete a file and remove it from all vector stores.
    
    Path parameters correspond to OpenAI's /v1/files/{file_id} endpoint.
    
    Returns deletion status.
    """
    try:
        # ADICIONA: Telemetria de início
        BackendTelemetry.emit("openai.file.delete.start", {
            "file_id": file_id
        })
        
        response = await openai_files_client.request(
            "DELETE", 
            endpoint=file_id,
        )
        
        # ADICIONA: Telemetria de sucesso
        deleted = response.get("deleted", False)
        BackendTelemetry.emit("openai.file.delete.response", {
            "file_id": file_id,
            "deleted": deleted
        })
        
        return {
            "success": True,
            "data": response,
            "message": "File deleted successfully",
            "deleted": deleted
        }
        
    except HTTPException as he:
        # ADICIONA: Telemetria de erro HTTP
        BackendTelemetry.log_error("file.delete", he, {"file_id": file_id})
        raise he
    except Exception as e:
        # ADICIONA: Telemetria de erro genérico
        BackendTelemetry.log_error("file.delete", e, {"file_id": file_id})
        raise HTTPException(
            status_code=500,
            detail=f"Error deleting file from OpenAI: {str(e)}"
        )
