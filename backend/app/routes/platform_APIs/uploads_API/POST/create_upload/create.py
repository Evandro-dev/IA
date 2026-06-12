# app\api\routes\platform_APIs\uploads_API\POST\create_upload\create.py
"""
Rota POST para execução de criação de upload na OpenAI.
"""
from fastapi import APIRouter, HTTPException
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field, field_validator, model_validator
from ...client import openai_client, VALID_PURPOSES, validate_mime_type_for_purpose, MAX_UPLOAD_SIZE
import logging

# ADICIONA: Importa telemetria
from .....telemetry.backend import BackendTelemetry

logger = logging.getLogger(__name__)

router = APIRouter()

# CORREÇÃO: Modelo para expires_after conforme documentação OpenAI
class ExpiresAfter(BaseModel):
    anchor: str = Field(default="created_at", description="Anchor timestamp")
    seconds: int = Field(..., ge=3600, le=2592000, description="Seconds after anchor (1h-30d)")

class CreateUploadRequest(BaseModel):
    bytes: int = Field(..., gt=0, description="The number of bytes in the file")
    filename: str = Field(..., description="The name of the file to upload")
    mime_type: str = Field(..., description="The MIME type of the file")
    purpose: str = Field(..., description="The intended purpose of the uploaded file")
    expires_after: Optional[ExpiresAfter] = Field(
        default=None, 
        description="The expiration policy for the file"
    )

    @field_validator("bytes")
    @classmethod
    def validate_bytes(cls, v):
        """Valida tamanho do arquivo (máximo 8GB)."""
        if v <= 0:
            raise ValueError('File size must be greater than 0')
        if v > MAX_UPLOAD_SIZE:
            raise ValueError(f'File size cannot exceed {MAX_UPLOAD_SIZE/(1024**3):.0f}GB')
        return v

    @field_validator("purpose")
    @classmethod
    def validate_purpose(cls, v):
        """Valida propósito conforme documentação OpenAI."""
        if v not in VALID_PURPOSES:
            raise ValueError(f'Invalid purpose. Valid values: {", ".join(VALID_PURPOSES)}')
        return v

    @model_validator(mode="after")
    def validate_mime_type(self):
        """Valida MIME type conforme propósito."""
        if not validate_mime_type_for_purpose(self.purpose, self.mime_type):
            raise ValueError(
                f'MIME type "{self.mime_type}" is not supported for purpose "{self.purpose}"'
            )
        return self

# CORREÇÃO: Rota alinhada com convenções REST
@router.post("/uploads",
             summary="Create an upload",
             response_description="The Upload object with status pending",
             tags=["uploads"])
async def create_upload(payload: CreateUploadRequest) -> Dict[str, Any]:
    """
    Create an intermediate Upload object that you can add Parts to.
    
    An Upload can accept at most 8 GB in total and expires after an hour 
    after you create it by default.
    
    Once you complete the Upload, we will create a File object that contains
    all the parts you uploaded.
    
    Request body corresponds to OpenAI's /v1/uploads endpoint.
    """
    try:
        # BACKEND: Telemetria de requisição chegando
        BackendTelemetry.emit("backend.uploads.create.received", {
            "filename": payload.filename,
            "bytes": payload.bytes,
            "purpose": payload.purpose
        })
        
        # Converte para dict
        payload_dict = payload.model_dump(exclude_none=True)
        
        # CORREÇÃO: Garante que expires_after seja incluído como dict se existir
        if payload.expires_after:
            # Verifica se é um Pydantic model ou dict
            if hasattr(payload.expires_after, 'model_dump'):
                payload_dict["expires_after"] = payload.expires_after.model_dump(exclude_none=True)
            elif isinstance(payload.expires_after, dict):
                payload_dict["expires_after"] = payload.expires_after
            else:
                payload_dict["expires_after"] = {"anchor": "created_at", "seconds": int(payload.expires_after)}
        
        # Envia para OpenAI usando nosso cliente (já é async)
        response = await openai_client.post("", json_data=payload_dict)

        # Garantir que o upstream retornou um JSON com o campo esperado
        if isinstance(response, dict):
            upload_id = response.get("id") or response.get("upload_id") or response.get("file_id")
            
            # BACKEND: Telemetria de sucesso no proxy
            BackendTelemetry.emit("backend.uploads.create.success", {
                "upload_id": upload_id,
                "filename": payload.filename,
                "bytes": payload.bytes
            })
            
            return {
                "success": True,
                "data": response,
                "message": "Upload created successfully",
                "upload_id": upload_id,
            }
        else:
            # Evita TypeError ao acessar .get em bytes/str
            raise HTTPException(
                status_code=502,
                detail=f"Invalid response from OpenAI uploads endpoint: expected JSON, got {type(response).__name__}"
            )
        
    except HTTPException as he:
        # ADICIONA: Telemetria de erro
        BackendTelemetry.log_error("upload.create", he, {"filename": payload.filename})
        raise he
    except ValueError as ve:
        # Captura erros de validação do Pydantic
        logger.error(f"Validation error in create_upload: {str(ve)}", exc_info=True)
        # ADICIONA: Telemetria de erro de validação
        BackendTelemetry.emit("openai.upload.create.validation_error", {
            "filename": payload.filename,
            "error": str(ve)
        }, level="error")
        raise HTTPException(status_code=422, detail=str(ve))
    except Exception as e:
        # Log completo do erro para debug
        logger.error(f"Error creating upload with OpenAI: {type(e).__name__}: {str(e)}", exc_info=True)
        # ADICIONA: Telemetria de erro genérico
        BackendTelemetry.log_error("upload.create", e, {"filename": payload.filename})
        raise HTTPException(
            status_code=500,
            detail=f"{type(e).__name__}: {str(e)}"
        )
