from __future__ import annotations

from app.core.settings import settings

DEFAULT_MODEL = getattr(settings, "OPENAI_MODEL", "gpt-4.1")
SSE_PING_INTERVAL_S = 15
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tif", ".tiff", ".svg"}
DEFAULT_RESPONSE_INCLUDE = (
    "file_search_call.results",
    "web_search_call.action.sources",
)
