# app/core/middlewares/__init__.py
"""Configurações de middlewares da aplicação.

Reexporta:
- setup_cors:   Configura o CORS com base no ambiente (dev/prod).
"""

from .cors import setup_cors

__all__ = ["setup_cors"]