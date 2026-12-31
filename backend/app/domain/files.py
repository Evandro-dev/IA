import re
from collections.abc import Sequence
from pathlib import PurePath

from .exceptions import Fault
from .formats import SUPPORTED_FORMATS, validate_mime_type_for_purpose
from .references import RemoteFile

MAX_DOCUMENT_BYTES = 50_000_000


def validate_documents(files: Sequence[RemoteFile]) -> None:
    sizes = [item.size for item in files if not item.mime.startswith("image/")]
    if any(size >= MAX_DOCUMENT_BYTES for size in sizes) or sum(sizes) > MAX_DOCUMENT_BYTES:
        raise Fault(413, "document_size", "Use menos de 50 MB por documento e até 50 MB no total.")


SIGNATURES = {
    ".pdf": (b"%PDF-", "application/pdf"),
    ".png": (b"\x89PNG\r\n\x1a\n", "image/png"),
    ".jpg": (b"\xff\xd8\xff", "image/jpeg"),
    ".jpeg": (b"\xff\xd8\xff", "image/jpeg"),
    ".gif": (b"GIF8", "image/gif"),
    ".webp": (b"RIFF", "image/webp"),
    ".doc": (b"\xd0\xcf\x11\xe0", "application/msword"),
    ".xlsx": (b"PK\x03\x04", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
    ".docx": (
        b"PK\x03\x04",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ),
}
TEXT = (set(SUPPORTED_FORMATS["assistants"]) - SIGNATURES.keys()) | {
    ".tsx",
    ".jsx",
    ".css",
    ".ini",
    ".yml",
    ".yaml",
    ".hpp",
    ".pm",
    ".toml",
    ".log",
    ".jsonl",
}


def validate_header(name: str, declared: str, head: bytes) -> str:
    if (
        not name
        or len(name) > 180
        or re.search(r'[\\/:<>|"*?\x00-\x1f]', name)
        or name.startswith(".")
        or name.endswith((" ", "."))
    ):
        raise Fault(422, "filename", "Nome de arquivo inválido.")
    suffix = PurePath(name).suffix.lower()
    mime = declared.partition(";")[0].strip().lower()
    unknown = mime in {"", "application/octet-stream"}
    if suffix in SIGNATURES:
        prefix, canonical = SIGNATURES[suffix]
        if (
            head.startswith(prefix)
            and (unknown or canonical == mime)
            and (suffix != ".webp" or head[8:12] == b"WEBP")
        ):
            return canonical
    elif (
        suffix in TEXT
        and b"\0" not in head
        and (
            unknown
            or mime.startswith("text/")
            or (
                mime != "application/pdf"
                and validate_mime_type_for_purpose("assistants", mime)
                and mime not in {m for _, m in SIGNATURES.values()}
            )
        )
    ):
        return "text/plain"
    raise Fault(415, "file_type", "Extensão, conteúdo ou tipo de arquivo inválido.")
