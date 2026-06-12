# app\api\routes\platform_APIs\files_API\GET\retrieve_file_content\retrieve_file_content.py
"""
Rota GET para recuperação de conteúdo de um arquivo na OpenAI.
"""
from fastapi import APIRouter, HTTPException, Path, Response
from ...client import openai_files_client

router = APIRouter()

# CORREÇÃO: Rota alinhada com a documentação da OpenAI
@router.get("/files/{file_id}/content",
             summary="Retrieve file content",
             response_description="The file content",
             tags=["files"])
async def retrieve_file_content(
    file_id: str = Path(..., description="The ID of the file to use for this request")
) -> Response:
    """
    Returns the contents of the specified file.
    
    Path parameters correspond to OpenAI's /v1/files/{file_id}/content endpoint.
    
    Returns the file content as a binary stream.
    """
    try:
        # Enviar requisição GET para OpenAI e obter conteúdo binário
        content = await openai_files_client.retrieve_file_content(file_id)
        
        # Retornar como resposta binária
        return Response(
            content=content,
            media_type="application/octet-stream",
            headers={
                "Content-Disposition": f'attachment; filename="{file_id}"',
                "X-File-ID": file_id
            }
        )
        
    except HTTPException as he:
        # Propaga exceções HTTP já tratadas
        raise he
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving file content from OpenAI: {str(e)}"
        )