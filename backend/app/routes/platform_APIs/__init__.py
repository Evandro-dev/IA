from fastapi import APIRouter

from ..containers_APIs import router as containers_router
from ..monitoring import router as monitoring_router
from ..responses import router as responses_router
from .files_API import (
    DELETE_ROUTERS as FILE_DELETE_ROUTERS,
    GET_ROUTERS as FILE_GET_ROUTERS,
    POST_ROUTERS as FILE_POST_ROUTERS,
    Files_API,
)
from .uploads_API import POST_ROUTERS as UPLOAD_POST_ROUTERS, Uploads_API

api_router = APIRouter()

api_router.include_router(responses_router)

for child_router in UPLOAD_POST_ROUTERS:
    api_router.include_router(child_router)

for child_router in [*FILE_GET_ROUTERS, *FILE_POST_ROUTERS, *FILE_DELETE_ROUTERS]:
    api_router.include_router(child_router)

api_router.include_router(monitoring_router)
api_router.include_router(containers_router)

__all__ = ["api_router", "Uploads_API", "Files_API"]
