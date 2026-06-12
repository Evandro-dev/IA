from __future__ import annotations

from openai import AsyncOpenAI

from app.core.settings import settings


def get_client() -> AsyncOpenAI:
    """
    Fábrica do cliente OpenAI (SDK 2.1.0).
    - Lê a API key do settings/env.
    - Define timeout global do httpx.
    - (Opcional) define 'project' e 'max_retries' se você usar no settings.
    """
    kwargs = dict(
        api_key=settings.OPENAI_API_KEY.get_secret_value(),
        timeout=getattr(settings, "OPENAI_TIMEOUT_S", 60.0),
    )

    # Opcionais (descomente se existirem no settings):
    if getattr(settings, "OPENAI_PROJECT", None):
        kwargs["project"] = settings.OPENAI_PROJECT
    if getattr(settings, "OPENAI_MAX_RETRIES", None) is not None:
        kwargs["max_retries"] = settings.OPENAI_MAX_RETRIES

    return AsyncOpenAI(**kwargs)


__all__ = ["get_client"]
