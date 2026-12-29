from fastapi import APIRouter, Depends

from app.api.admin import metrics, policies
from app.api.ai import containers, responses
from app.api.identity import (
    account,
    auth,
    deletion,
    devices,
    email,
    identities,
    preferences,
    recovery,
    registration,
)
from app.api.workspace import conversations, files, memory, projects, tasks
from app.core.dependencies import require_admin

router = APIRouter(prefix="/api/v1")
for module in (
    auth,
    registration,
    recovery,
    identities,
    account,
    devices,
    deletion,
    email,
    preferences,
    projects,
    memory,
    conversations,
    files,
    containers,
    responses,
    tasks,
):
    router.include_router(module.router)

admin = APIRouter(dependencies=[Depends(require_admin)])
admin.include_router(policies.router)
admin.include_router(metrics.router)
router.include_router(admin)
