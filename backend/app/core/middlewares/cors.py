# app/core/middlewares/cors.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.settings import settings


def setup_cors(app: FastAPI) -> None:
    """
    Configura o middleware CORS com base no ambiente.
    - Desenvolvimento: libera todas as origens (ideal para localhost e ngrok).
    - Produção: utiliza as origens definidas em BACKEND_CORS_ORIGINS.
    """
    if settings.is_production:
        # Em produção, usa a lista do .env ou um fallback seguro
        origins = settings.BACKEND_CORS_ORIGINS
        if not origins:
            origins = ["*"]  # fallback opcional
    else:
        # Desenvolvimento: aceita qualquer origem (localhost, ngrok, etc.)
        origins = ["*"]

    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )