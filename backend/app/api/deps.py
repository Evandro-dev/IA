from app.core.settings import settings, Settings
from .openai.client import get_client


def get_app_settings() -> Settings:
    return settings


def get_openai_client():
    return get_client()


__all__ = ["get_app_settings", "get_openai_client"]
