from fastapi import APIRouter

from .admin.policy import router as policy_admin_router
from .continuation.route import router as continue_router
from .downloads.container_file import router as container_file_download_router
from .streaming.route import router as stream_router

router = APIRouter()
router.include_router(stream_router)
router.include_router(continue_router)
router.include_router(container_file_download_router)
router.include_router(policy_admin_router)

__all__ = ["router"]
