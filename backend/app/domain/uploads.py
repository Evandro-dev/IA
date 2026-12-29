from typing import Protocol


class FileReader(Protocol):
    async def read(self, size: int = -1) -> bytes: ...
    async def seek(self, offset: int) -> int | None: ...


class IncomingFile(FileReader, Protocol):
    """A seekable, bounded upload provided by the transport."""

    @property
    def filename(self) -> str | None: ...
    @property
    def content_type(self) -> str | None: ...
    @property
    def size(self) -> int | None: ...
