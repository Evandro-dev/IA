"""Managed containers are remote, have no network and expire on inactivity."""

from pathlib import PurePosixPath

from openai import AsyncOpenAI

from app.domain.contracts import Fault
from app.infra.models import Resource


async def create(client: AsyncOpenAI, title: str):
    result = await client.containers.create(
        name=title,
        memory_limit="1g",
        network_policy={"type": "disabled"},
        expires_after={"anchor": "last_active_at", "minutes": 20},
    )
    return result.id


async def attach(client: AsyncOpenAI, container: Resource, file: Resource):
    result = await client.containers.files.create(container.remote, file_id=file.remote)
    return result.id


async def discover(client: AsyncOpenAI, container: Resource):
    async for entry in client.containers.files.list(container.remote, limit=100):
        if entry.container_id != container.remote:
            raise Fault(502, "container", "Referência externa rejeitada.")
        yield entry.id, PurePosixPath(entry.path).name, entry.bytes
