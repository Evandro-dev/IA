# app\api\routes\platform_APIs\uploads_API\POST\add_upload_part\add_part.py
"""
Rota POST para adicionar uma parte ao upload na OpenAI.

Adiciona um Part (chunk) a um Upload object existente.
"""
from fastapi import APIRouter, HTTPException, Path, UploadFile, File
from typing import Dict, Any
from ...client import openai_client

# ADICIONA: Importa telemetria
from .....telemetry.backend import BackendTelemetry

router = APIRouter()

# CORREÇÃO: Rota alinhada com a documentação da OpenAI
@router.post("/uploads/{upload_id}/parts",
             summary="Add a part to an upload",
             response_description="Upload Part object",
             tags=["uploads"])
async def add_upload_part(
    upload_id: str = Path(..., description="The ID of the Upload"),
    data: UploadFile = File(..., description="The chunk of bytes for this Part")
) -> Dict[str, Any]:
    """
    Add a Part to an Upload object. A Part represents a chunk of bytes 
    from the file you are trying to upload.
    
    Each Part can be at most 64 MB, and you can add Parts until you hit 
    the Upload maximum of 8 GB.
    
    It is possible to add multiple Parts in parallel. You can decide the 
    intended order of the Parts when you complete the Upload.
    
    Path parameters and request body correspond to OpenAI's 
    /v1/uploads/{upload_id}/parts endpoint.
    """
    try:
        # ADICIONA: Telemetria de início
        BackendTelemetry.emit("openai.upload.part.start", {
            "upload_id": upload_id,
            "filename": data.filename,
            "content_type": data.content_type
        })
        
        # Lê o conteúdo do arquivo (chunk)
        file_content = await data.read()
        
        # BACKEND: Telemetria de chunk recebido
        BackendTelemetry.emit("backend.uploads.part.received", {
            "upload_id": upload_id,
            "size_kb": round(len(file_content) / 1024, 1)
        })
        if len(file_content) > 64 * 1024 * 1024:
            # ADICIONA: Telemetria de validação falha
            BackendTelemetry.emit("openai.upload.part.validation_error", {
                "upload_id": upload_id,
                "error": "Part size cannot exceed 64 MB",
                "size": len(file_content)
            }, level="error")
            raise HTTPException(
                status_code=422,
                detail="Part size cannot exceed 64 MB"
            )
        
        # ADICIONA: Telemetria antes de enviar
        BackendTelemetry.emit("openai.upload.part.sending", {
            "upload_id": upload_id,
            "size_bytes": len(file_content)
        })
        
        # Prepara arquivo para upload multipart
        # CORREÇÃO: Campo deve ser "data" conforme documentação OpenAI
        files = {
            "data": (
                data.filename or "chunk.dat",
                file_content,
                data.content_type or "application/octet-stream"
            )
        }
        
        # Envia para OpenAI usando nosso cliente
        # CORREÇÃO: O cliente já monta a URL completa
        response = await openai_client.post(
            f"{upload_id}/parts",
            files=files
        )
        
        # ADICIONA: Telemetria de sucesso
        part_id = response.get("id")
        BackendTelemetry.emit("openai.upload.part.response", {
            "upload_id": upload_id,
            "part_id": part_id,
            "size_bytes": len(file_content)
        })
        
        # BACKEND: Telemetria de sucesso no proxy
        BackendTelemetry.emit("backend.uploads.part.success", {
            "upload_id": upload_id,
            "part_id": part_id,
            "size_kb": round(len(file_content) / 1024, 1)
        })
        
        # BUGFIX: Retorna apenas 'data' e 'id' do part (sem 'upload_id' redundante)
        return {
            "success": True,
            "data": response,
            "message": "Part added successfully",
            "id": part_id
        }
        
    except HTTPException as he:
        # ADICIONA: Telemetria de erro HTTP
        BackendTelemetry.log_error("upload.part", he, {"upload_id": upload_id})
        raise he
    except Exception as e:
        # ADICIONA: Telemetria de erro genérico
        BackendTelemetry.log_error("upload.part", e, {"upload_id": upload_id})
        raise HTTPException(
            status_code=500,
            detail=f"Error adding part to upload: {str(e)}"
        )
