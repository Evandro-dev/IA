# app/core/errors/domain.py
from __future__ import annotations

from typing import Any, Iterable


class DomainError(Exception):
    """
    Erros de negócio, desacoplados de HTTP.
    Use `code` para identificar programaticamente o tipo do erro (ex.: "uploads.chunk_too_large").
    """
    def __init__(
        self,
        message: str,
        *,
        code: str = "domain_error",
        details: dict[str, Any] | None = None,
        status_code: int = 400,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.details: dict[str, Any] = details or {}
        self.status_code = status_code

    def __str__(self) -> str:  # pragma: no cover
        return f"{self.code}: {self.message}"


class DomainValidationError(DomainError):
    """Erro de validação de regra de negócio (diferente do RequestValidationError do FastAPI)."""
    def __init__(
        self,
        message: str = "Dados inválidos.",
        *,
        errors: Iterable[dict[str, Any]] | None = None,
        details: dict[str, Any] | None = None,
        code: str = "validation_error",
        status_code: int = 422,
    ) -> None:
        super().__init__(message, code=code, details=details, status_code=status_code)
        self.errors: list[dict[str, Any]] = list(errors or [])


class NotFound(DomainError):
    def __init__(self, message: str = "Recurso não encontrado.", **kw: Any) -> None:
        super().__init__(message, code="not_found", status_code=404, **kw)


class Conflict(DomainError):
    def __init__(self, message: str = "Conflito de estado.", **kw: Any) -> None:
        super().__init__(message, code="conflict", status_code=409, **kw)


class PermissionDenied(DomainError):
    def __init__(self, message: str = "Permissão negada.", **kw: Any) -> None:
        super().__init__(message, code="permission_denied", status_code=403, **kw)


class RateLimited(DomainError):
    def __init__(self, message: str = "Muitas solicitações.", **kw: Any) -> None:
        super().__init__(message, code="rate_limited", status_code=429, **kw)


class ExternalServiceError(DomainError):
    """Erros vindos de serviços externos (ex.: SDK da OpenAI), mas tratados no domínio."""
    def __init__(self, message: str = "Falha em serviço externo.", **kw: Any) -> None:
        super().__init__(message, code="external_service_error", status_code=502, **kw)


class StreamingError(DomainError):
    """Use para falhas durante streams/SSE."""
    def __init__(self, message: str = "Falha no stream.", **kw: Any) -> None:
        super().__init__(message, code="streaming_error", status_code=500, **kw)


# Helpers de ergonomia para o domínio
def ensure(condition: bool, *, message: str, code: str = "domain_error", **ctx: Any) -> None:
    """Atalho para validar invariantes."""
    if not condition:
        raise DomainError(message, code=code, details=ctx)


def raise_not_found(entity: str, **ctx: Any) -> None:
    raise NotFound(f"{entity} não encontrado.", details=ctx)
