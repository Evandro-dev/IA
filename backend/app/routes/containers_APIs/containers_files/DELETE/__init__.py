# app/api/routes/containers_APIs/containers_files_API/DELETE/__init__.py

from .delete_a_container_file import router as delete_container_file_router

__all__ = ["delete_container_file_router"]

DELETE = __all__