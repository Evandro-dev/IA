# app/api/routes/containers_APIs/containers_files_API/POST/__init__.py

from .create_container_file import router as create_container_file_router

__all__ = ["create_container_file_router"]

POST = __all__