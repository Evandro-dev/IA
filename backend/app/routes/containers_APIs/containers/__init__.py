# app/api/routes/containers_APIs/containers_API/__init__.py
"""
Pacote de rotas para Containers da OpenAI - Multi-Router Approach.
"""

# Importar os routers dos submódulos
from .GET import list_containers_router, retrieve_container_router
from .POST import create_container_router
from .DELETE import delete_container_router

# Cliente
from .client import openai_containers_client

# Definir explicitamente os routers importados
GET_ROUTERS = [list_containers_router, retrieve_container_router]
POST_ROUTERS = [create_container_router]
DELETE_ROUTERS = [delete_container_router]

# Compilar todas as exportações
__all__ = [
    # Routers GET
    "list_containers_router",
    "retrieve_container_router",
    # Router POST
    "create_container_router",
    # Router DELETE
    "delete_container_router",
    # Cliente
    "openai_containers_client",
    # Listas de routers (opcional)
    "GET_ROUTERS",
    "POST_ROUTERS",
    "DELETE_ROUTERS"
]

# Variável principal para exportação organizada
Containers_API = {
    "routers": {
        "GET": GET_ROUTERS,
        "POST": POST_ROUTERS,
        "DELETE": DELETE_ROUTERS
    },
    "client": openai_containers_client
}