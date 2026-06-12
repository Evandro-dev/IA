# app\api\routes\platform_APIs\files_API\GET\__init__.py
from .list_files import router as list_files_router
from .retrieve_file import router as retrieve_file_router
from .retrieve_file_content import router as retrieve_file_content_router

__all__ = [
    "list_files_router",
    "retrieve_file_router",
    "retrieve_file_content_router"
]

GET = __all__