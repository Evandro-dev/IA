from .DELETE import delete_file_router
from .GET import list_files_router, retrieve_file_content_router, retrieve_file_router
from .POST import upload_file_router
from .client import openai_files_client
from .validation import (
    SUPPORTED_FORMATS,
    SUPPORTED_MIME_TYPES,
    VALID_PURPOSES,
    validate_extension_for_purpose,
    validate_mime_type_for_purpose,
    validate_purpose,
)

GET_ROUTERS = [list_files_router, retrieve_file_router, retrieve_file_content_router]
POST_ROUTERS = [upload_file_router]
DELETE_ROUTERS = [delete_file_router]

Files_API = {
    "routers": {
        "GET": GET_ROUTERS,
        "POST": POST_ROUTERS,
        "DELETE": DELETE_ROUTERS,
    },
    "constants": {
        "VALID_PURPOSES": VALID_PURPOSES,
        "SUPPORTED_FORMATS": SUPPORTED_FORMATS,
        "SUPPORTED_MIME_TYPES": SUPPORTED_MIME_TYPES,
    },
    "validation": {
        "validate_purpose": validate_purpose,
        "validate_mime_type_for_purpose": validate_mime_type_for_purpose,
        "validate_extension_for_purpose": validate_extension_for_purpose,
    },
    "client": openai_files_client,
}

__all__ = [
    "DELETE_ROUTERS",
    "Files_API",
    "GET_ROUTERS",
    "POST_ROUTERS",
    "SUPPORTED_FORMATS",
    "SUPPORTED_MIME_TYPES",
    "VALID_PURPOSES",
    "delete_file_router",
    "list_files_router",
    "openai_files_client",
    "retrieve_file_content_router",
    "retrieve_file_router",
    "upload_file_router",
    "validate_extension_for_purpose",
    "validate_mime_type_for_purpose",
    "validate_purpose",
]
