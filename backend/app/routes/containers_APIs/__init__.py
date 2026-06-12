# app/api/routes/containers_APIs/__init__.py
from fastapi import APIRouter
from .containers import (
    list_containers_router,
    retrieve_container_router,
    create_container_router,
    delete_container_router,
    Containers_API  # ← constante organizada
)
from .containers_files import (
    list_container_files_router,
    retrieve_container_file_router,
    retrieve_container_file_content_router,
    create_container_file_router,
    delete_container_file_router,
    Container_Files_API  # ← constante organizada da nova API
)

router = APIRouter()

# Incluir todos os routers individuais da Containers API (original)
router.include_router(list_containers_router)
router.include_router(retrieve_container_router)
router.include_router(create_container_router)
router.include_router(delete_container_router)

# Incluir todos os routers individuais da Container Files API (nova)
router.include_router(create_container_file_router)
router.include_router(list_container_files_router)
router.include_router(retrieve_container_file_router)
router.include_router(retrieve_container_file_content_router)
router.include_router(delete_container_file_router)

__all__ = ["router", "Containers_API", "Container_Files_API"]