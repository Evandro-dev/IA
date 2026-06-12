from __future__ import annotations

from app.core.settings import settings

BASE_URL = settings.OPENAI_API_BASE_URL.rstrip("/") + "/uploads"
DEFAULT_HEADERS = {
    "Authorization": f"Bearer {settings.OPENAI_API_KEY.get_secret_value()}",
    "User-Agent": "OpenAI-Uploads-Proxy/1.0",
}
TIMEOUT = 120.0

__all__ = ["BASE_URL", "DEFAULT_HEADERS", "TIMEOUT"]
