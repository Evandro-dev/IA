# app\api\routes\containers_APIs\containers_API\POST\__init__.py
from .create_container import router as create_container_router

__all__ = ["create_container_router"]
POST = __all__