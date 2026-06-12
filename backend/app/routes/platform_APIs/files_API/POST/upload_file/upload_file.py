# app\api\routes\platform_APIs\files_API\POST\upload_file\upload_file.py
"""
Rota POST para upload de arquivo na OpenAI.
"""
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from typing import Dict, Any, Optional
import os
from ...client import openai_files_client, VALID_PURPOSES, SUPPORTED_FORMATS

router = APIRouter()

# CORREÇÃO: Rota alinhada com a documentação da OpenAI
@router.post("/files/upload",
             summary="Upload a file",
             response_description="The uploaded File object",
             tags=["files"])
async def upload_file_execute_route(
    file: UploadFile = File(...),
    purpose: str = Form(...),
    expires_after_anchor: Optional[str] = Form(None),
    expires_after_seconds: Optional[int] = Form(None)
) -> Dict[str, Any]:
    """
    Upload a file that can be used across various OpenAI endpoints.
    
    Individual files can be up to 512 MB, and the size of all files uploaded 
    by one organization can be up to 1 TB.
    
    The Assistants API supports files up to 2 million tokens and of specific file types.
    The Fine-tuning API only supports .jsonl files.
    The Batch API only supports .jsonl files up to 200 MB in size.
    
    Request body corresponds to OpenAI's /v1/files endpoint.
    """
    try:
        # ===== VALIDAÇÃO 1: Purpose =====
        if purpose not in VALID_PURPOSES:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid purpose '{purpose}'. Valid values: {', '.join(VALID_PURPOSES)}"
            )
        
        # Ler o conteúdo do arquivo
        file_content = await file.read()
        file_size = len(file_content)
        
        # ===== VALIDAÇÃO 2: Tamanho geral (512MB) =====
        if file_size > 512 * 1024 * 1024:
            raise HTTPException(
                status_code=400,
                detail="File too large. Maximum size is 512MB."
            )
        
        # ===== VALIDAÇÃO 3: Formato do arquivo =====
        filename = file.filename or "file"
        file_extension = os.path.splitext(filename)[1].lower()
        allowed_extensions = SUPPORTED_FORMATS.get(purpose, [])
        
        if allowed_extensions and file_extension not in allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"For purpose '{purpose}', only the following formats are allowed: {', '.join(allowed_extensions) if allowed_extensions else 'All formats'}"
            )
        
        # ===== VALIDAÇÃO 4: Tamanhos específicos por purpose =====
        # Batch: máximo 200MB
        if purpose == "batch" and file_size > 200 * 1024 * 1024:
            raise HTTPException(
                status_code=400,
                detail="Files for 'batch' purpose have a 200MB limit."
            )
        
        # Fine-tune: deve ser .jsonl
        if purpose == "fine-tune" and file_extension != ".jsonl":
            raise HTTPException(
                status_code=400,
                detail="Files for fine-tuning must have .jsonl extension"
            )
        
        # ===== VALIDAÇÃO 5: expires_after =====
        # Validar que ambos ou nenhum são fornecidos
        if (expires_after_anchor is None) != (expires_after_seconds is None):
            raise HTTPException(
                status_code=400,
                detail="To set expiration, provide both 'expires_after_anchor' and 'expires_after_seconds', or neither."
            )
        
        # Preparar expires_after se fornecido
        expires_after = None
        if expires_after_anchor and expires_after_seconds:
            # Validar anchor
            if expires_after_anchor != "created_at":
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid anchor '{expires_after_anchor}'. Must be 'created_at'."
                )
            
            # Validar seconds (1 hora a 30 dias)
            if expires_after_seconds < 3600 or expires_after_seconds > 2592000:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid seconds '{expires_after_seconds}'. Must be between 3600 (1 hour) and 2592000 (30 days)."
                )
            
            expires_after = {
                "anchor": expires_after_anchor,
                "seconds": expires_after_seconds
            }
        
        # ===== ENVIAR PARA OPENAI =====
        response = await openai_files_client.upload_file(
            purpose=purpose,
            file_content=file_content,
            filename=filename,
            content_type=file.content_type or "application/octet-stream",
            expires_after=expires_after
        )
        
        return {
            "success": True,
            "data": response,
            "message": "File uploaded successfully",
            "file_id": response.get("id"),
            "metadata": {
                "filename": filename,
                "purpose": purpose,
                "size_bytes": file_size,
                "expires_after": "set" if expires_after else "OpenAI default"
            }
        }
        
    except HTTPException as he:
        # Propaga exceções HTTP já tratadas
        raise he
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error uploading file to OpenAI: {str(e)}"
        )