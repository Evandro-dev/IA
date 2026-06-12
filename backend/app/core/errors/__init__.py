# app/core/errors/__init__.py
"""
Pacote de erros do backend.

Exporta:
- Problem (RFC 7807) e utilidades/handlers HTTP
- Atalhos HTTPException (http_400, http_413, etc.)
- Exceções de domínio e helpers
"""

from .http import (
    Problem,
    register_exception_handlers,
    sse_error_event,
    # atalhos HTTP
    http_error,
    http_400,
    http_401,
    http_403,
    http_404,
    http_409,
    http_413,
    http_415,
    http_422,
    http_429,
    http_500,
)

from .domain import (
    DomainError,
    DomainValidationError,
    NotFound,
    Conflict,
    PermissionDenied,
    RateLimited,
    ExternalServiceError,
    StreamingError,
    ensure,
    raise_not_found,
)

__all__ = [
    # HTTP / Problem Details
    "Problem",
    "register_exception_handlers",
    "sse_error_event",
    # Atalhos HTTP
    "http_error",
    "http_400",
    "http_401",
    "http_403",
    "http_404",
    "http_409",
    "http_413",
    "http_415",
    "http_422",
    "http_429",
    "http_500",
    # Domain errors
    "DomainError",
    "DomainValidationError",
    "NotFound",
    "Conflict",
    "PermissionDenied",
    "RateLimited",
    "ExternalServiceError",
    "StreamingError",
    # Helpers
    "ensure",
    "raise_not_found",
]
