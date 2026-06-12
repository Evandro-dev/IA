# app/core/__init__.py
from importlib import metadata

__all__ = [
    # Configurações
    "settings",
    "get_settings",
    "Settings",
    # CORS
    "setup_cors",
    # Swagger
    "setup_docs",
    "tags_metadata",
    # Erros (mais frequentes)
    "register_exception_handlers",
    "http_400",
    "http_404",
    "http_500",
    "Problem",
    "__version__",
]

try:
    __version__ = metadata.version("toninho-backend")
except metadata.PackageNotFoundError:
    __version__ = "0.0.0"

# settings
from .settings import settings, get_settings, Settings

# middlewares
from .middlewares import setup_cors

# docs
from .docs.swagger import setup_docs, tags_metadata

# errors (seleção)
from .errors import register_exception_handlers, http_400, http_404, http_500, Problem