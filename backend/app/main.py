from __future__ import annotations

from fastapi import FastAPI
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.core import (
    settings,
    setup_docs,
    setup_cors,
    register_exception_handlers,
)
from app.routes import api_router, devtools_router, mount_frontend, telemetry_router

try:
    from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware
except ImportError:
    raise ImportError("ProxyHeadersMiddleware could not be imported from uvicorn. Please ensure uvicorn is installed.")

# Cria a aplicação sem nenhum parâmetro de documentação
app = FastAPI()

# 1. Configuração da documentação (Swagger/OpenAPI)
setup_docs(app)

# 2. Handlers globais de erro (RFC 7807)
register_exception_handlers(app)

# 3. Middleware de confiança para proxy (headers X-Forwarded-*)
app.add_middleware(ProxyHeadersMiddleware, trusted_hosts=["*"])

# 4. Middleware de restrição de hosts (segurança)
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=[
        "localhost",
        "127.0.0.1",
    ],
)

# 5. CORS inteligente (dev/prod) – via barrel
setup_cors(app)

# 6. Rotas da aplicação
app.include_router(api_router)
app.include_router(devtools_router)
app.include_router(telemetry_router)

# 7. Frontend estático com fallback SPA
mount_frontend(app, spa_fallback=True)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", **settings.uvicorn_kwargs)
