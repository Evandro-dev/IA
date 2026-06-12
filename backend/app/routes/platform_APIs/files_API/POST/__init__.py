# app\api\routes\platform_APIs\files_API\POST\__init__.py
from .upload_file import router as upload_file_router

__all__ = [
    "upload_file_router"
]

POST = __all__