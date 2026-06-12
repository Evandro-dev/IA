# app/api/routes/monitoring/__init__.py
"""
Agrupa as rotas de monitoramento padrão e reexporta o router de DevTools
para ser incluído diretamente no app (sem herdar o prefixo /api/monitoring).
"""

from fastapi import APIRouter

from .ai_devtools import router as devtools_router

# Rotas de monitoramento "clássicas" (com prefixo /api/monitoring)
router = APIRouter(prefix="/api/monitoring", tags=["monitoring"])

__all__ = ["router", "devtools_router"]