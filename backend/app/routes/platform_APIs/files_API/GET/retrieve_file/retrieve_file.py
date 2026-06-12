# app\api\routes\platform_APIs\files_API\GET\retrieve_file\retrieve_file.py
"""
Rota GET para recuperação de informações de um arquivo na OpenAI.
"""
from fastapi import APIRouter, HTTPException, Path
from typing import Dict, Any
from ...client import openai_files_client

router = APIRouter()

# CORREÇÃO: Rota alinhada com a documentação da OpenAI
@router.get("/files/{file_id}",
             summary="Retrieve file information",
             response_description="The File object matching the specified ID",
             tags=["files"])
async def retrieve_file(
    file_id: str = Path(..., description="The ID of the file to use for this request")
) -> Dict[str, Any]:
    """
    Returns information about a specific file.
    
    Path parameters correspond to OpenAI's /v1/files/{file_id} endpoint.
    
    Returns the File object matching the specified ID.
    """
    try:
        # Enviar requisição GET para OpenAI
        response = await openai_files_client.retrieve_file(file_id)
        
        return {
            "success": True,
            "data": response,
            "message": "File information retrieved successfully"
        }
        
    except HTTPException as he:
        # Propaga exceções HTTP já tratadas
        raise he
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving file information from OpenAI: {str(e)}"
        )