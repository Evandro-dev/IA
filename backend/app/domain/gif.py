"""Check GIF framing without decompressing untrusted pixels."""

from typing import BinaryIO

from app.domain.exceptions import Fault

# Enough for a full 64 MiB upload in 255-byte sub-blocks, with room for extensions.
MAX_BLOCKS = 1_000_000


def require_static_gif(source: BinaryIO) -> None:
    def invalid():
        return Fault(415, "gif", "Envie um GIF estático válido ou converta a imagem para PNG.")

    def take(count: int) -> bytes:
        chunk = source.read(count)
        if len(chunk) != count:
            raise invalid()
        return chunk

    def palette(flags: int) -> None:
        if flags & 0x80:
            take(3 << ((flags & 7) + 1))

    blocks = 0

    def sub_blocks(*, require_data: bool = False) -> None:
        nonlocal blocks
        while size := take(1)[0]:
            blocks += 1
            if blocks > MAX_BLOCKS:
                raise invalid()
            take(size)
            require_data = False
        if require_data:
            raise invalid()

    source.seek(0)
    try:
        header = take(13)
        if header[:6] not in (b"GIF87a", b"GIF89a") or b"\0\0" in (header[6:8], header[8:10]):
            raise invalid()
        palette(header[10])
        frame = False
        while blocks < MAX_BLOCKS:
            blocks += 1
            marker = take(1)
            if marker == b"\x21":
                take(1)  # Extension label
                sub_blocks()
            elif marker == b"\x2c" and not frame:
                descriptor = take(9)
                if b"\0\0" in (descriptor[4:6], descriptor[6:8]):
                    raise invalid()
                palette(descriptor[8])
                if not 2 <= take(1)[0] <= 8:
                    raise invalid()
                sub_blocks(require_data=True)
                frame = True
            elif marker == b"\x3b" and frame and not source.read(1):
                return
            else:
                raise invalid()
        raise invalid()
    finally:
        source.seek(0)
