# app\api\routes\platform_APIs\uploads_API\POST\complete_upload\complete.py
"""
Rota POST para execução de completação de upload na OpenAI.

Recebe part_ids e completa upload na OpenAI.
"""
from fastapi import APIRouter, HTTPException, Path
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from ...client import openai_client

# ADICIONA: Importa telemetria
from .....telemetry.backend import BackendTelemetry

router = APIRouter()

class CompleteUploadRequest(BaseModel):
    part_ids: List[str] = Field(
        ..., 
        description="The ordered list of Part IDs"
    )
    md5: Optional[str] = Field(
        default=None, 
        description="The optional md5 checksum for the file contents"
    )

# CORREÇÃO: Rota alinhada com a documentação da OpenAI
@router.post("/uploads/{upload_id}/complete",
             summary="Complete an upload",
             response_description="Upload object with status completed and file property",
             tags=["uploads"])
async def complete_upload(
    upload_id: str = Path(..., description="The ID of the Upload to complete"),
    request: CompleteUploadRequest = None
) -> Dict[str, Any]:
    """
    Complete an upload by providing ordered list of Part IDs.
    
    Within the returned Upload object, there is a nested File object 
    that is ready to use in the rest of the platform.
    
    The number of bytes uploaded upon completion must match the number 
    of bytes initially specified when creating the Upload object.
    
    No Parts may be added after an Upload is completed.
    
    Path parameters and request body correspond to OpenAI's 
    /v1/uploads/{upload_id}/complete endpoint.
    """
    try:
        # ADICIONA: Telemetria de início
        BackendTelemetry.emit("openai.upload.complete.start", {
            "upload_id": upload_id,
            "part_count": len(request.part_ids) if request else 0
        })
        
        # BUGFIX: Validar que request não é None
        if not request:
            # ADICIONA: Telemetria de erro de validação
            BackendTelemetry.emit("openai.upload.complete.validation_error", {
                "upload_id": upload_id,
                "error": "Request body is required"
            }, level="error")
            raise HTTPException(
                status_code=422,
                detail="Request body is required"
            )
        
        # BACKEND: Telemetria de requisição recebida
        BackendTelemetry.emit("backend.uploads.complete.received", {
            "upload_id": upload_id,
            "part_count": len(request.part_ids)
        })
        
        # Validação básica: part_ids não pode estar vazio
        if not request.part_ids:
            # ADICIONA: Telemetria de erro de validação
            BackendTelemetry.emit("openai.upload.complete.validation_error", {
                "upload_id": upload_id,
                "error": "part_ids must contain at least one Part ID"
            }, level="error")
            raise HTTPException(
                status_code=422,
                detail="part_ids must contain at least one Part ID"
            )
        
        # Prepara payload conforme documentação da OpenAI
        payload = {"part_ids": request.part_ids}
        
        if request.md5:
            # CORREÇÃO: md5 é opcional, só adiciona se fornecido
            payload["md5"] = request.md5
        
        # ADICIONA: Telemetria antes de enviar
        BackendTelemetry.emit("openai.upload.complete.sending", {
            "upload_id": upload_id,
            "part_count": len(request.part_ids)
        })
        
        # Envia para OpenAI usando nosso cliente
        # CORREÇÃO: O cliente já monta a URL completa
        response = await openai_client.post(
            f"{upload_id}/complete",
            json_data=payload
        )
        
        # ADICIONA: Telemetria de sucesso
        file_id = response.get("file", {}).get("id")
        BackendTelemetry.emit("openai.upload.complete.response", {
            "upload_id": upload_id,
            "file_id": file_id,
            "part_count": len(request.part_ids)
        })
        
        # BACKEND: Telemetria de sucesso no proxy
        BackendTelemetry.emit("backend.uploads.complete.success", {
            "upload_id": upload_id,
            "file_id": file_id,
            "part_count": len(request.part_ids)
        })
        
        # Verifica se a resposta contém o campo 'file' (indicando sucesso)
        if "file" in response:
            return {
                "success": True,
                "data": response,
                "message": "Upload completed successfully",
                "file_id": file_id,
                "upload_id": response.get("id")
            }
        else:
            return {
                "success": True,
                "data": response,
                "message": "Upload processing completed",
                "upload_id": response.get("id")
            }
        
    except HTTPException as he:
        # ADICIONA: Telemetria de erro HTTP
        BackendTelemetry.log_error("upload.complete", he, {"upload_id": upload_id})
        raise he
    except Exception as e:
        # ADICIONA: Telemetria de erro genérico
        BackendTelemetry.log_error("upload.complete", e, {"upload_id": upload_id})
        raise HTTPException(
            status_code=500,
            detail=f"Error completing upload with OpenAI: {str(e)}"
        )
