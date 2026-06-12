"""
POST endpoint para criar um arquivo em um container (Containers Files).

OpenAI: POST /v1/containers/{container_id}/files

Este endpoint aceita:
1) multipart/form-data com campo "file" (upload direto), OU
2) application/json com body {"file_id": "file_..."} para copiar um arquivo já existente (Files API) para o container.
"""
from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, HTTPException, Path, Request

from ...client import openai_container_files_client

router = APIRouter()


@router.post(
    "/containers/{container_id}/files",
    summary="Create a container file",
    description=(
        "Creates a container file. Send either multipart/form-data with a 'file' field, "
        "or application/json with a 'file_id' referencing an OpenAI File (Files API). "
        "(OpenAI Containers Files API)"
    ),
    response_description="The created container file object",
    tags=["container_files"],
)
async def create_container_file(
    request: Request,
    container_id: str = Path(
        ...,
        description="The ID of the container",
        examples=["cntr_682e0e7318108198aa783fd921ff305e08e78805b9fdbb04"],
    ),
) -> Dict[str, Any]:
    try:
        content_type = request.headers.get("content-type", "")

        # 1) multipart upload
        if content_type.startswith("multipart/form-data"):
            form = await request.form()
            file = form.get("file")
            if file is None:
                raise HTTPException(status_code=400, detail="File must be provided for multipart upload")

            # Evitar ambiguidade com o modo JSON
            if form.get("file_id") is not None:
                raise HTTPException(
                    status_code=400,
                    detail="When uploading via multipart/form-data, do not include file_id. Use JSON mode for file_id.",
                )

            return await openai_container_files_client.create_container_file(container_id=container_id, file=file)

        # 2) JSON mode: {"file_id": "file_..."}
        payload = await request.json()
        file_id = payload.get("file_id")
        if not file_id or not isinstance(file_id, str):
            raise HTTPException(status_code=400, detail="JSON body must include a 'file_id' string")

        return await openai_container_files_client.create_container_file(container_id=container_id, file_id=file_id)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating container file in OpenAI: {str(e)}")