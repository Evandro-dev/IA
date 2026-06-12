# app\api\routes\containers_APIs\containers_API\DELETE\__init__.py
from .delete_a_container import router as delete_container_router

__all__ = ["delete_container_router"]
DELETE = __all__