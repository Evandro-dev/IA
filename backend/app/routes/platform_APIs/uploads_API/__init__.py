from .POST import (
    add_upload_part_router,
    cancel_upload_router,
    complete_upload_router,
    create_upload_router,
)
from .client import openai_client
from .validation import (
    DEFAULT_EXPIRATION,
    MAX_PART_SIZE,
    MAX_UPLOAD_SIZE,
    SUPPORTED_FORMATS,
    SUPPORTED_MIME_TYPES,
    VALID_PURPOSES,
    validate_extension_for_purpose,
    validate_mime_type_for_purpose,
    validate_purpose,
)

POST_ROUTERS = [
    create_upload_router,
    add_upload_part_router,
    complete_upload_router,
    cancel_upload_router,
]

Uploads_API = {
    "routers": {"POST": POST_ROUTERS},
    "constants": {
        "VALID_PURPOSES": VALID_PURPOSES,
        "SUPPORTED_FORMATS": SUPPORTED_FORMATS,
        "SUPPORTED_MIME_TYPES": SUPPORTED_MIME_TYPES,
        "MAX_PART_SIZE": MAX_PART_SIZE,
        "MAX_UPLOAD_SIZE": MAX_UPLOAD_SIZE,
        "DEFAULT_EXPIRATION": DEFAULT_EXPIRATION,
    },
    "validation": {
        "validate_purpose": validate_purpose,
        "validate_mime_type_for_purpose": validate_mime_type_for_purpose,
        "validate_extension_for_purpose": validate_extension_for_purpose,
    },
    "client": openai_client,
}

__all__ = [
    "DEFAULT_EXPIRATION",
    "MAX_PART_SIZE",
    "MAX_UPLOAD_SIZE",
    "POST_ROUTERS",
    "SUPPORTED_FORMATS",
    "SUPPORTED_MIME_TYPES",
    "Uploads_API",
    "VALID_PURPOSES",
    "add_upload_part_router",
    "cancel_upload_router",
    "complete_upload_router",
    "create_upload_router",
    "openai_client",
    "validate_extension_for_purpose",
    "validate_mime_type_for_purpose",
    "validate_purpose",
]
