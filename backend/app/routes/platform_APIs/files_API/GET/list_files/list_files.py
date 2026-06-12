# app\api\routes\platform_APIs\files_API\GET\list_files\list_files.py
"""
Rota GET para listagem de arquivos na OpenAI.
"""
from fastapi import APIRouter, HTTPException, Query
from typing import Dict, Any, Optional
from ...client import openai_files_client, VALID_PURPOSES

router = APIRouter()

# CORREÇÃO: Rota alinhada com a documentação da OpenAI
@router.get("/files",
            summary="List files",
            response_description="List of File objects",
            tags=["files"])
async def list_files(
    after: Optional[str] = Query(None, description="A cursor for use in pagination"),
    limit: Optional[int] = Query(10000, description="A limit on the number of objects to be returned (1-10,000)", ge=1, le=10000),
    order: Optional[str] = Query("desc", description="Sort order: 'asc' or 'desc'"),
    purpose: Optional[str] = Query(None, description="Only return files with the given purpose")
) -> Dict[str, Any]:
    """
    Returns a list of files.
    
    Query parameters correspond to OpenAI's /v1/files endpoint.
    
    The list can be paginated and filtered by purpose.
    """
    try:
        # Validar parâmetros
        if order and order not in ['asc', 'desc']:
            raise HTTPException(
                status_code=400,
                detail='order must be "asc" or "desc"'
            )
        
        if purpose and purpose not in VALID_PURPOSES:
            raise HTTPException(
                status_code=400,
                detail=f'purpose must be one of: {", ".join(VALID_PURPOSES)}'
            )
        
        # Preparar parâmetros de query para OpenAI
        params = {}
        if after:
            params["after"] = after
        
        # CORREÇÃO: OpenAI usa limite padrão 10000
        if limit:
            params["limit"] = limit
        
        if order:
            params["order"] = order
        
        if purpose:
            params["purpose"] = purpose
        
        # Enviar requisição GET para OpenAI
        # CORREÇÃO: Usar o método correto do cliente
        response = await openai_files_client.request("GET", params=params)
        
        return {
            "success": True,
            "data": response,
            "message": "Files listed successfully",
            "metadata": {
                "count": len(response.get("data", [])),
                "has_more": response.get("has_more", False),
                "first_id": response.get("first_id"),
                "last_id": response.get("last_id")
            }
        }
        
    except HTTPException as he:
        # Propaga exceções HTTP já tratadas
        raise he
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error listing files from OpenAI: {str(e)}"
        )