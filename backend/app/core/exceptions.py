from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from openai import OpenAIError
from redis.exceptions import RedisError
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse, Response

from app.ai.gateway import upstream
from app.domain.exceptions import Fault
from app.schemas.common import Problem


def problem(status: int, code: str, message: str):
    return JSONResponse(Problem(code=code, message=message).model_dump(), status_code=status)


def install(app: FastAPI):
    @app.exception_handler(Fault)
    async def domain(_: Request, e: Fault):
        response = problem(e.status, e.code, e.message)
        if e.status == 429:
            response.headers["Retry-After"] = "60"
        return response

    @app.exception_handler(HTTPException)
    async def http(request: Request, e: HTTPException):
        if e.status_code == 404 and request.url.path.startswith("/assets/"):
            return Response(status_code=404)
        return problem(e.status_code, "http_error", "Requisição recusada.")

    @app.exception_handler(RequestValidationError)
    async def validation(_: Request, e: RequestValidationError):
        return problem(422, "invalid", "Confira os dados enviados.")

    @app.exception_handler(SQLAlchemyError)
    @app.exception_handler(RedisError)
    async def storage(_: Request, e: Exception):
        return problem(503, "storage", "Persistência temporariamente indisponível.")

    @app.exception_handler(OpenAIError)
    async def provider_error(_: Request, e: OpenAIError):
        fault = upstream(e)
        return problem(fault.status, fault.code, fault.message)
