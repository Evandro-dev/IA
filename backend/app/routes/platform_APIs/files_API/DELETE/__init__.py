# app\api\routes\platform_APIs\files_API\DELETE\__init__.py
from .delete_file import router as delete_file_router

__all__ = [
    "delete_file_router"
]

DELETE = __all__