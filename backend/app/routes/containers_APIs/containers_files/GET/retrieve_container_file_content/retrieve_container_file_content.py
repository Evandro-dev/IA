# app/api/routes/containers_APIs/containers_files_API/GET/retrieve_container_file_content/retrieve_container_file_content.py
"""
GET endpoint para recuperar o conteúdo binário de um arquivo de um container.
Documentação OpenAI: https://api.openai.com/v1/containers/{container_id}/files/{file_id}/content
"""
from fastapi import APIRouter, Path, HTTPException, Response
from ...client import openai_container_files_client

router = APIRouter()

@router.get("/containers/{container_id}/files/{file_id}/content",
            summary="Retrieve container file content",
            description="Retrieves the binary content of a file from a container (OpenAI API).",
            response_description="The binary content of the container file",
            tags=["container_files"])
async def retrieve_container_file_content(
    container_id: str = Path(..., description="The ID of the container",
                           examples=["cntr_682e0e7318108198aa783fd921ff305e08e78805b9fdbb04"]),
    file_id: str = Path(..., description="The ID of the file to retrieve content from",
                      examples=["cfile_682e0e8a43c88191a7978f477a09bdf5"])
) -> Response:
    """
    Retrieve container file content.
    
    Retrieves the binary content of a specific file from a container.
    
    Args:
        container_id (str): The ID of the container (required)
        file_id (str): The ID of the file to retrieve content from (required)
    
    Returns:
        Response: Binary response with the file content and appropriate headers.
    
    Raises:
        HTTPException: If the file is not found or there's an API error
    
    Note:
        This endpoint returns raw binary data, not JSON.
    
    Example:
        GET /containers/cntr_123/files/cfile_456/content
    
    Example Response:
        Binary content of the file with appropriate Content-Type header.
    """
    try:
        # Obter o conteúdo binário do arquivo
        content = await openai_container_files_client.retrieve_container_file_content(
            container_id=container_id,
            file_id=file_id
        )
        
        # Criar uma resposta com o conteúdo binário
        # Nota: Não sabemos o tipo MIME exato, então usamos application/octet-stream
        # Em uma implementação real, poderíamos tentar inferir o tipo do nome do arquivo
        # ou armazenar o tipo MIME quando o arquivo for criado.
        return Response(
            content=content,
            media_type="application/octet-stream",
            headers={
                "Content-Disposition": f'attachment; filename="{file_id}"',
                "X-Container-ID": container_id,
                "X-File-ID": file_id
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving container file content from OpenAI: {str(e)}"
        )