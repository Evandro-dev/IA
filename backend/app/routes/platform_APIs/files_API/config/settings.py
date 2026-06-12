from __future__ import annotations

from app.core.settings import settings

BASE_URL = "https://api.openai.com/v1/files"
DEFAULT_HEADERS = {
    "Authorization": f"Bearer {settings.OPENAI_API_KEY.get_secret_value()}",
    "User-Agent": "OpenAI-Files-Proxy/1.0",
}
TIMEOUT = 300.0

__all__ = ["BASE_URL", "DEFAULT_HEADERS", "TIMEOUT"]
