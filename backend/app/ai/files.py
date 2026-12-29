import asyncio
import re
from codecs import getincrementaldecoder
from collections.abc import AsyncGenerator
from contextlib import suppress

from openai import AsyncOpenAI, NotFoundError, OpenAIError

from app.domain.exceptions import Fault
from app.domain.references import RemoteFile
from app.domain.uploads import FileReader

PART = 8 * 1024**2
TTL = 86400


async def create_thread(client: AsyncOpenAI) -> str:
    return (await client.conversations.create()).id


async def inspect_text(file: FileReader):
    decoder = getincrementaldecoder("utf-8")()
    tail = b""
    try:
        while chunk := await file.read(128 * 1024):
            decoder.decode(chunk)
            if b"\x00" in chunk:
                raise Fault(415, "binary", "Conteúdo binário em texto.")
            if re.search(
                rb"-----BEGIN [A-Z ]*PRIVATE KEY-----|sk-(?:proj-)?[A-Za-z0-9_-]{32,}|(?i:OPENAI_API_KEY)\s*=\s*[^\s]+",
                tail + chunk,
            ):
                raise Fault(422, "credential", "O arquivo parece conter uma credencial.")
            tail = chunk[-256:]
        decoder.decode(b"", final=True)
    except UnicodeDecodeError as exc:
        raise Fault(415, "encoding", "Envie texto em UTF-8.") from exc
    finally:
        await file.seek(0)


async def upload(client: AsyncOpenAI, file: FileReader, name: str, mime: str, size: int) -> str:
    if size <= PART:
        result = await client.files.create(
            file=(name, await file.read(), mime),
            purpose="user_data",
            expires_after={"anchor": "created_at", "seconds": TTL},
        )
        return result.id
    request = await client.uploads.create(
        bytes=size,
        filename=name,
        mime_type=mime,
        purpose="user_data",
        expires_after={"anchor": "created_at", "seconds": TTL},
    )
    complete = False
    try:
        parts = []
        while chunk := await file.read(PART):
            part = await client.uploads.parts.create(request.id, data=chunk)
            parts.append(part.id)
        result = await client.uploads.complete(request.id, part_ids=parts)
        if not result.file:
            raise Fault(502, "upload", "Envio incompleto.")
        complete = True
        return result.file.id
    finally:
        if not complete:
            with suppress(OpenAIError):
                await asyncio.shield(client.uploads.cancel(request.id))


async def download(client: AsyncOpenAI, file: RemoteFile) -> AsyncGenerator[bytes]:
    if file.kind == "image" and file.parent:
        import base64

        response = await client.responses.retrieve(file.parent)
        for item in response.output:
            if item.type == "image_generation_call" and item.id == file.remote and item.result:
                yield base64.b64decode(item.result, validate=True)
                return
        raise Fault(404, "missing", "Imagem ausente.")
    if file.parent:
        stream = client.containers.files.content.with_streaming_response.retrieve(
            file.remote, container_id=file.parent
        )
    else:
        stream = client.files.with_streaming_response.content(file.remote)
    async with stream as response:
        async for chunk in response.iter_bytes(65536):
            yield chunk


async def delete_remote(client: AsyncOpenAI, item: RemoteFile):
    try:
        match item.kind:
            case "image":
                return
            case "thread":
                # Deleting the thread alone leaves its items on the provider.
                for _ in range(50):
                    page = await client.conversations.items.list(item.remote, limit=100)
                    if not page.data:
                        break
                    for entry in page.data:
                        if not entry.id:
                            raise ValueError("Identificador ausente")
                        with suppress(NotFoundError):
                            await client.conversations.items.delete(
                                entry.id, conversation_id=item.remote
                            )
                else:
                    raise TimeoutError
                await client.conversations.delete(item.remote)
            case "container":
                await client.containers.delete(item.remote)
            case "artifact" if item.parent:
                await client.containers.files.delete(item.remote, container_id=item.parent)
            case "file":
                await client.files.delete(item.remote)
            case "response":
                await client.responses.delete(item.remote)
            case _:
                raise ValueError("Tipo desconhecido")
    except NotFoundError:
        pass
