# app/core/errors/http.py
from __future__ import annotations

import json
import uuid
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import JSONResponse

# OpenAI SDK 2.1.0
from openai._exceptions import (
    OpenAIError,
    APIError,
    APIStatusError,
    APIResponseValidationError,
    RateLimitError,
)

from app.core.errors.domain import (
    DomainError,
    DomainValidationError,
)

# ===== Problem Details (RFC 7807) =====

class Problem(BaseModel):
    type: str = Field(default="about:blank", description="URI que identifica o tipo de erro.")
    title: str
    status: int
    detail: str | None = None
    instance: str | None = None
    code: str | None = None
    errors: list[dict[str, Any]] | None = None
    trace_id: str | None = None
    upstream: dict[str, Any] | None = None  # dados do provedor externo (ex.: openai)
    extra: dict[str, Any] | None = None

    def response(self) -> JSONResponse:
        return JSONResponse(self.model_dump(exclude_none=True), status_code=self.status)


# ===== Utilidades =====

def _http_title(status: int) -> str:
    try:
        return HTTPStatus(status).phrase
    except Exception:  # pragma: no cover
        return "Error"

def _get_trace_id(request: Request) -> str:
    rid = getattr(request.state, "trace_id", None) or request.headers.get("x-request-id")
    if not rid:
        rid = uuid.uuid4().hex
    request.state.trace_id = rid
    return rid

def sse_error_event(problem: Problem, *, event: str = "error") -> str:
    """
    Formata um evento SSE de erro. Útil em endpoints de stream.
    Ex.: yield sse_error_event(problem)
    """
    payload = json.dumps({"error": problem.model_dump(exclude_none=True)}, ensure_ascii=False)
    return f"event: {event}\ndata: {payload}\n\n"


# ===== Construtores de Problem =====

def _problem_from_domain(exc: DomainError, request: Request) -> Problem:
    return Problem(
        title=_http_title(exc.status_code),
        status=exc.status_code,
        detail=exc.message,
        code=exc.code,
        errors=getattr(exc, "errors", None),
        trace_id=_get_trace_id(request),
        instance=str(request.url),
        extra=exc.details or None,
    )

def _problem_from_openai(exc: OpenAIError, request: Request) -> Problem:
    # Base
    status = 502
    title = _http_title(status)
    upstream: dict[str, Any] = {
        "service": "openai",
        "request_id": getattr(exc, "request_id", None),
        "code": getattr(exc, "code", None),
        "param": getattr(exc, "param", None),
        "type": getattr(exc, "type", None),
        "class": exc.__class__.__name__,
    }

    if isinstance(exc, APIStatusError):
        status = int(getattr(exc, "status_code", 502) or 502)
        title = _http_title(status)

    elif isinstance(exc, APIResponseValidationError):
        status = 502
        title = "Bad Gateway (Upstream contract)"

    elif isinstance(exc, APIError):
        status = 502
        title = _http_title(status)

    # Rate limit explicitamente preserva 429
    if isinstance(exc, RateLimitError):
        status = 429
        title = _http_title(status)

    detail = str(getattr(exc, "message", None) or exc) or "Erro no provedor OpenAI."

    return Problem(
        title=title,
        status=status,
        detail=detail,
        code="openai_error",
        trace_id=_get_trace_id(request),
        instance=str(request.url),
        upstream=upstream,
    )

def _problem_from_request_validation(exc: RequestValidationError, request: Request) -> Problem:
    return Problem(
        title=_http_title(422),
        status=422,
        detail="A requisição possui dados inválidos.",
        code="request_validation_error",
        errors=exc.errors(),
        trace_id=_get_trace_id(request),
        instance=str(request.url),
    )

def _problem_from_starlette(exc: StarletteHTTPException, request: Request) -> Problem:
    return Problem(
        title=_http_title(exc.status_code),
        status=exc.status_code,
        detail=exc.detail if isinstance(exc.detail, str) else json.dumps(exc.detail),
        code="http_error",
        trace_id=_get_trace_id(request),
        instance=str(request.url),
    )

def _problem_from_unhandled(exc: Exception, request: Request) -> Problem:
    return Problem(
        title=_http_title(500),
        status=500,
        detail="Erro interno inesperado.",
        code="internal_error",
        trace_id=_get_trace_id(request),
        instance=str(request.url),
        extra={"class": exc.__class__.__name__},
    )


# ===== Atalhos para levantar HTTPException (usado nas rotas) =====

def http_error(
    status: int,
    detail: str | dict | None = None,
    *,
    headers: dict[str, str] | None = None,
) -> None:
    """
    Levanta uma HTTPException que será capturada pelos handlers globais e
    convertida para Problem Details (RFC 7807).
    """
    raise StarletteHTTPException(status_code=status, detail=detail or _http_title(status), headers=headers)

def http_400(detail: str = "Requisição inválida.", *, headers: dict[str, str] | None = None) -> None:
    http_error(400, detail, headers=headers)

def http_401(detail: str = "Não autenticado.", *, headers: dict[str, str] | None = None) -> None:
    http_error(401, detail, headers=headers)

def http_403(detail: str = "Permissão negada.", *, headers: dict[str, str] | None = None) -> None:
    http_error(403, detail, headers=headers)

def http_404(detail: str = "Recurso não encontrado.", *, headers: dict[str, str] | None = None) -> None:
    http_error(404, detail, headers=headers)

def http_409(detail: str = "Conflito de estado.", *, headers: dict[str, str] | None = None) -> None:
    http_error(409, detail, headers=headers)

def http_413(detail: str = "Payload muito grande.", *, headers: dict[str, str] | None = None) -> None:
    http_error(413, detail, headers=headers)

def http_415(detail: str = "Tipo de mídia não suportado.", *, headers: dict[str, str] | None = None) -> None:
    http_error(415, detail, headers=headers)

def http_422(detail: str = "Dados inválidos.", *, headers: dict[str, str] | None = None) -> None:
    http_error(422, detail, headers=headers)

def http_429(detail: str = "Muitas solicitações.", *, headers: dict[str, str] | None = None) -> None:
    http_error(429, detail, headers=headers)

def http_500(detail: str = "Erro interno do servidor.", *, headers: dict[str, str] | None = None) -> None:
    http_error(500, detail, headers=headers)


# ===== Registro dos handlers =====

def register_exception_handlers(app: FastAPI) -> None:
    """
    Registra handlers globais padronizados.
    Chame em app.main:  `register_exception_handlers(app)`
    """

    @app.exception_handler(DomainValidationError)
    async def _domain_validation_handler(request: Request, exc: DomainValidationError):
        return _problem_from_domain(exc, request).response()

    @app.exception_handler(DomainError)
    async def _domain_handler(request: Request, exc: DomainError):
        return _problem_from_domain(exc, request).response()

    @app.exception_handler(RequestValidationError)
    async def _fastapi_validation_handler(request: Request, exc: RequestValidationError):
        return _problem_from_request_validation(exc, request).response()

    @app.exception_handler(StarletteHTTPException)
    async def _http_exception_handler(request: Request, exc: StarletteHTTPException):
        return _problem_from_starlette(exc, request).response()

    @app.exception_handler(OpenAIError)
    async def _openai_error_handler(request: Request, exc: OpenAIError):
        return _problem_from_openai(exc, request).response()

    @app.exception_handler(Exception)
    async def _unhandled_handler(request: Request, exc: Exception):
        # Última linha de defesa – não vaza stack trace
        return _problem_from_unhandled(exc, request).response()
