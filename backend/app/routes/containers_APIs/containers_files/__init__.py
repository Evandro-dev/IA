# app/api/routes/containers_APIs/containers_files_API/__init__.py
"""
Pacote de rotas para Container Files API da OpenAI.
Gerencia arquivos dentro de containers para uso com Code Interpreter.
"""

# Importar os routers dos submódulos
from .GET import list_container_files_router, retrieve_container_file_router, retrieve_container_file_content_router
from .POST import create_container_file_router
from .DELETE import delete_container_file_router

# Cliente
from .client import openai_container_files_client

# Definir explicitamente os routers importados
GET_ROUTERS = [list_container_files_router, retrieve_container_file_router, retrieve_container_file_content_router]
POST_ROUTERS = [create_container_file_router]
DELETE_ROUTERS = [delete_container_file_router]

# Compilar todas as exportações
__all__ = [
    # Routers GET
    "list_container_files_router",
    "retrieve_container_file_router",
    "retrieve_container_file_content_router",
    # Router POST
    "create_container_file_router",
    # Router DELETE
    "delete_container_file_router",
    # Cliente
    "openai_container_files_client",
    # Listas de routers (opcional)
    "GET_ROUTERS",
    "POST_ROUTERS",
    "DELETE_ROUTERS"
]

# Variável principal para exportação organizada
Container_Files_API = {
    "routers": {
        "GET": GET_ROUTERS,
        "POST": POST_ROUTERS,
        "DELETE": DELETE_ROUTERS
    },
    "client": openai_container_files_client
}