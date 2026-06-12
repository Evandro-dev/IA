# app\api\routes\platform_APIs\uploads_API\POST\__init__.py
from .create_upload import router as create_upload_router
from .add_upload_part import router as add_upload_part_router
from .complete_upload import router as complete_upload_router
from .cancel_upload import router as cancel_upload_router

__all__ = [
    "create_upload_router",
    "add_upload_part_router", 
    "complete_upload_router",
    "cancel_upload_router"
]

POST = __all__