from __future__ import annotations

import os

VALID_PURPOSES = ["assistants", "batch", "fine-tune", "vision", "user_data", "evals"]

SUPPORTED_FORMATS = {
    "fine-tune": [".jsonl"],
    "batch": [".jsonl"],
    "assistants": [
        ".txt",
        ".pdf",
        ".doc",
        ".docx",
        ".rtf",
        ".md",
        ".json",
        ".csv",
        ".tsv",
        ".xml",
        ".html",
        ".htm",
        ".py",
        ".js",
        ".ts",
        ".java",
        ".cpp",
        ".c",
        ".h",
        ".cs",
        ".go",
        ".rb",
        ".php",
        ".scala",
        ".swift",
        ".kt",
        ".rs",
        ".sh",
        ".pl",
        ".lua",
        ".r",
        ".sql",
    ],
    "vision": [".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tiff", ".webp"],
    "user_data": [],
    "evals": [],
}

SUPPORTED_MIME_TYPES = {
    "fine-tune": ["application/jsonl", "text/jsonl"],
    "batch": ["application/jsonl", "text/jsonl"],
    "assistants": [
        "text/plain",
        "text/markdown",
        "text/html",
        "application/json",
        "application/pdf",
        "text/csv",
        "text/tab-separated-values",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/msword",
        "application/rtf",
        "text/x-python",
        "application/javascript",
        "text/javascript",
        "text/x-typescript",
        "text/x-java",
        "text/x-c++",
        "text/x-c",
        "text/x-csharp",
        "text/x-go",
        "text/x-ruby",
        "text/x-php",
        "text/x-scala",
        "text/x-swift",
        "text/x-kotlin",
        "text/x-rust",
        "text/x-shellscript",
        "text/x-perl",
        "text/x-lua",
        "text/x-r",
        "text/x-sql",
        "application/xml",
        "text/x-yaml",
    ],
    "vision": ["image/jpeg", "image/png", "image/gif", "image/webp", "image/bmp", "image/tiff"],
    "user_data": [],
    "evals": [],
}

MAX_PART_SIZE = 64 * 1024 * 1024
MAX_UPLOAD_SIZE = 8 * 1024 * 1024 * 1024
DEFAULT_EXPIRATION = 3600


def _normalize_purpose(purpose: str) -> str:
    return str(purpose or "").strip().lower()


def _normalize_mime_type(mime_type: str) -> str:
    return str(mime_type or "").split(";", 1)[0].strip().lower()


def _normalize_filename(filename: str) -> str:
    return str(filename or "").strip()


def validate_purpose(purpose: str) -> bool:
    return _normalize_purpose(purpose) in VALID_PURPOSES


def validate_mime_type_for_purpose(purpose: str, mime_type: str) -> bool:
    normalized_purpose = _normalize_purpose(purpose)
    normalized_mime_type = _normalize_mime_type(mime_type)
    if normalized_purpose not in SUPPORTED_MIME_TYPES:
        return False
    allowed_mimes = SUPPORTED_MIME_TYPES[normalized_purpose]
    return len(allowed_mimes) == 0 or normalized_mime_type in allowed_mimes


def validate_extension_for_purpose(purpose: str, filename: str) -> bool:
    normalized_purpose = _normalize_purpose(purpose)
    if normalized_purpose not in SUPPORTED_FORMATS:
        return False
    allowed_exts = SUPPORTED_FORMATS[normalized_purpose]
    if len(allowed_exts) == 0:
        return True
    return os.path.splitext(_normalize_filename(filename))[1].lower() in allowed_exts


__all__ = [
    "DEFAULT_EXPIRATION",
    "MAX_PART_SIZE",
    "MAX_UPLOAD_SIZE",
    "SUPPORTED_FORMATS",
    "SUPPORTED_MIME_TYPES",
    "VALID_PURPOSES",
    "validate_extension_for_purpose",
    "validate_mime_type_for_purpose",
    "validate_purpose",
]
