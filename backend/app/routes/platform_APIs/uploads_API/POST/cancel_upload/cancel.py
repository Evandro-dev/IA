"""
Rota POST para cancelamento de upload na OpenAI.

Cancela um upload pendente na OpenAI.
"""
from fastapi import APIRouter, HTTPException, Path
from typing import Dict, Any
from ...client import openai_client

# ADICIONA: Importa telemetria
from .....telemetry.backend import BackendTelemetry

router = APIRouter()

# CORREÇÃO: Rota alinhada com a documentação da OpenAI
@router.post("/uploads/{upload_id}/cancel",
             summary="Cancel an upload",
             response_description="Upload object with status cancelled",
             tags=["uploads"])
async def cancel_upload(
    upload_id: str = Path(..., description="The ID of the Upload to cancel")
) -> Dict[str, Any]:
    """
    Cancel an Upload. No Parts may be added after an Upload is cancelled.
    
    Path parameters correspond to OpenAI's /v1/uploads/{upload_id}/cancel endpoint.
    
    Returns the Upload object with status cancelled.
    """
    try:
        # ADICIONA: Telemetria de início
        BackendTelemetry.emit("openai.upload.cancel.start", {
            "upload_id": upload_id
        })
        
        # Envia POST vazio para endpoint de cancelamento da OpenAI
        # A OpenAI espera um POST sem body para o endpoint de cancelamento
        response = await openai_client.post(
            f"{upload_id}/cancel",
            json_data={}  # JSON vazio conforme documentação
            # O método post() do openai_client NÃO tem parâmetro 'operation'
        )
        
        # ADICIONA: Telemetria de sucesso
        BackendTelemetry.emit("openai.upload.cancel.response", {
            "upload_id": upload_id,
            "status": response.get("status", "unknown")
        })
        
        # BACKEND: Telemetria de sucesso no proxy
        BackendTelemetry.emit("backend.uploads.cancel.success", {
            "upload_id": upload_id,
            "status": response.get("status", "unknown")
        })
        
        # BUGFIX: Remove duplicação de código - retorna sempre a mesma estrutura
        return {
            "success": True,
            "data": response,
            "message": "Upload cancelled successfully",
            "upload_id": response.get("id"),
            "status": response.get("status")
        }
        
    except HTTPException as he:
        # ADICIONA: Telemetria de erro HTTP
        BackendTelemetry.log_error("upload.cancel", he, {"upload_id": upload_id})
        raise he
    except Exception as e:
        # ADICIONA: Telemetria de erro genérico
        BackendTelemetry.log_error("upload.cancel", e, {"upload_id": upload_id})
        raise HTTPException(
            status_code=500,
            detail=f"Error cancelling upload with OpenAI: {str(e)}"
        )
