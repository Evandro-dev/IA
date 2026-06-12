# app/core/docs.py
from fastapi import FastAPI

# Tags reutilizáveis (pode importar de outro lugar se preferir)
tags_metadata = [
    {
        "name": "uploads",
        "description": "Uploads API - Multipart uploads to OpenAI (up to 8GB)",
    },
    {
        "name": "files",
        "description": "Files API - File management in OpenAI (up to 512MB)",
    },
    {
        "name": "ai",
        "description": "AI Responses - Streaming responses via Server-Sent Events",
    },
    {
        "name": "containers",
        "description": "Containers API - Container management for Code Interpreter",
    },
    {
        "name": "monitoring",
        "description": "Monitoring and development tools",
    }
]

def setup_docs(app: FastAPI) -> None:
    """Configura a documentação OpenAPI (Swagger/ReDoc)."""
    app.title = "OpenAI Proxy Backend API"
    app.description = """Backend proxy para integração com serviços OpenAI.

    Funcionalidades:

    1- Uploads API - Uploads em múltiplas partes (até 8GB)
    2- Files API - Gerenciamento de arquivos (até 512MB)
    3- AI Responses - Streaming de respostas via SSE
    4- Monitoring - Saúde do sistema e métricas
    5- Containers - Gerenciamento de containers para Code Interpreter

    Documentação OpenAI:
    Uploads API https://platform.openai.com/docs/api-reference/uploads
    Files API https://platform.openai.com/docs/api-reference/files
    """
    app.version = "1.0.0"
    app.contact = {
        "name": "Evandro Souza",
        "email": "microlife@outlook.com.br",
        "url": "https://example.com"
    }
    app.openapi_tags = tags_metadata