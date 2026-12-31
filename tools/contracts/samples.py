"""Synthetic SDK and ASGI traffic. Only imported in the isolated probe."""

import asyncio
import json
from contextlib import ExitStack
from io import BytesIO
from types import SimpleNamespace as NS
from typing import get_args, get_type_hints
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import httpx2 as http
import openai
from app.ai.files import upload
from app.ai.gateway import events
from app.core.config import settings
from app.core.dependencies import get_current_user, get_runtime
from app.core.principal import Principal
from app.core.runtime import Runtime
from app.domain.context import Context
from app.domain.exceptions import Fault
from app.entrypoints.main import create_app
from app.schemas.ai.responses import Turn
from app.services.ai import runs
from openai.types import FileCreateParams

from .snapshots import operations, pointer, require
from .usage import inventory

MIB = 1024**2


async def internal():
    app = create_app()
    app.dependency_overrides.update({get_runtime: lambda: NS(), get_current_user: lambda: NS()})

    async def chunks():
        yield b"test"

    async with http.AsyncClient(
        transport=http.ASGITransport(app=app), base_url="http://localhost"
    ) as client:
        invalid = await client.get("/api/v1/files/invalid")
        with patch(
            "app.api.workspace.files.use_cases.open_content",
            new=AsyncMock(return_value=("sample.bin", chunks())),
        ):
            binary = await client.get(f"/api/v1/files/{uuid4()}/content")
    require(binary.status_code == 200 and binary.content == b"test" and invalid.status_code == 422)
    schema = app.openapi()
    endpoints = operations(schema)
    media = endpoints["GET /api/v1/files/{id}/content"]["responses"]["200"]["content"]
    errors = endpoints["GET /api/v1/files/{id}"]["responses"]["422"]
    error = errors["content"]["application/json"]["schema"]
    if "$ref" in error:
        error = pointer(schema, error["$ref"])
    return {
        "operations": len(endpoints),
        "media": sorted(media),
        "received": binary.headers["content-type"].split(";")[0],
        "attachment": binary.headers.get("content-disposition", "").startswith("attachment"),
        "declared": sorted(error.get("properties", {})),
        "actual": sorted(invalid.json()),
        "same_422": sum(op["responses"].get("422") == errors for op in endpoints.values()),
    }


async def documents(client, sizes, *, image=False, code=False, reuse=False, mixed=False):
    """Exercise begin's size guard, with repositories and persistence replaced in memory."""
    user = Principal(id=uuid4(), session=uuid4(), identity=MagicMock(admin=False))
    chat = NS(id=uuid4(), previous=None, thread=None, container=None)
    cfg = settings.model_copy(
        update={"openai_code_interpreter": code, "ai_provider": "mock" if mixed else "disabled"}
    )
    rt = Runtime(sessions=MagicMock(), cache=None, cfg=cfg, provider=client)
    files = [
        NS(
            id=uuid4(),
            kind="file",
            name="a.png" if image else "a.pdf",
            size=size,
            mime="image/png" if image else "application/pdf",
            deleting=False,
            saved=reuse or (mixed and index > 0),
            project_id=None,
            conversation_id=None,
            digest="f" * 64,
            expires_at=None,
        )
        for index, size in enumerate(sizes)
    ]
    body = Turn(request_id=uuid4(), attachments=[item.id for item in files], code=code)
    context = Context([], "", "", 16000)
    with ExitStack() as stack:
        for name in ("locked", "idle", "add_resource", "add_run", "add_message", "notice"):
            stack.enter_context(patch.object(runs, name))
        for name in ("deleted_request", "existing_request"):
            stack.enter_context(patch.object(runs.store, name, return_value=False))
        stack.enter_context(patch.object(runs, "owned", side_effect=[chat, *files]))
        stack.enter_context(patch.object(runs, "build", return_value=context))
        try:
            _, _, prepared, _ = await runs.begin(rt, user, chat.id, body)
        except Fault as error:
            if error.status != 413:
                raise
            return False
    if mixed:
        return True
    for index, item in enumerate(prepared):
        item.remote = f"file-{index}"
    async for _ in events(client, cfg, body, chat, prepared, context):
        pass
    return True


class BoundedFile(BytesIO):
    def read(self, size: int | None = -1, /) -> bytes:
        require(size is not None and 0 < size <= MIB, "O SDK tentou ler o arquivo inteiro.")
        return super().read(size)


def multipart(request):
    content = request.headers["content-type"]
    require(content.startswith("multipart/form-data; boundary="))
    boundary = b"--" + content.partition("boundary=")[2].strip('"').encode()
    fields = {}
    for part in request.content.split(boundary)[1:-1]:
        head, sep, value = part.partition(b"\r\n\r\n")
        name = head.partition(b'name="')[2].partition(b'"')[0].decode()
        require(sep and name and name not in fields and value.endswith(b"\r\n"))
        fields[name] = value[:-2]
    return fields


async def observe():
    fixture = b"%PDF-" + b"a" * (8 * MIB) + b"end"
    bodies = []
    uploads: dict[str, object] = {}
    attempt = "ok"

    async def stub(request):
        path = request.url.path.removeprefix("/v1/")
        if path == "files":
            if attempt == "cancel":
                raise asyncio.CancelledError()
            if attempt == "failure":
                return http.Response(500, json={"error": {"message": "synthetic"}})
            parts = multipart(request)
            uploads.update(
                operation="POST /files",
                purpose=parts["purpose"].decode(),
                fields=sorted({key.partition("[")[0] for key in parts}),
                size=len(parts["file"]),
                intact=parts["file"] == fixture,
                expiration=parts.get("expires_after[anchor]") == b"created_at"
                and parts.get("expires_after[seconds]") == b"86400",
            )
            return http.Response(200, json={"id": "file_test"})
        if path == "responses":
            payload = json.loads(request.content)
            content = payload["input"][-1]["content"]
            bodies.append({"fields": sorted(payload), "types": [item["type"] for item in content]})
            return http.Response(
                200, content=b"data: [DONE]\n\n", headers={"Content-Type": "text/event-stream"}
            )
        raise RuntimeError("Rota fora da simulação.")

    samples = []
    async with openai.AsyncOpenAI(
        api_key="synthetic",
        base_url="https://mock.invalid/v1",
        max_retries=0,
        http_client=http.AsyncClient(transport=http.MockTransport(stub)),
    ) as client:
        calls = inventory(client)
        for attempt in ("ok", "failure", "cancel"):
            try:
                with BoundedFile(fixture) as stream:
                    reference = await upload(
                        client, stream, "sample.pdf", "application/pdf", len(fixture)
                    )
            except openai.InternalServerError:
                require(attempt == "failure")
                uploads["rejected"] = True
            except asyncio.CancelledError:
                if attempt != "cancel":
                    raise
                uploads["cancelled"] = True
            else:
                require(attempt == "ok" and reference == "file_test")
        for case, sizes, options in [
            ("pdf", [55 * MIB], {}),
            ("sum", [30 * MIB] * 2, {}),
            ("reuse", [30 * MIB] * 2, {"reuse": True}),
            ("single_limit", [50_000_000], {}),
            ("below_limit", [49_999_999], {}),
            ("sum_limit", [25_000_000] * 2, {"reuse": True}),
            ("above_sum", [25_000_000, 25_000_001], {}),
            ("small", [1 * MIB], {}),
            ("over_local", [(settings.max_upload_mb + 1) * MIB], {}),
            ("image", [1 * MIB], {"image": True}),
            ("tool", [51 * MIB], {"code": True}),
        ]:
            accepted = await documents(client, sizes, **options)
            sample = bodies.pop() if accepted else {"fields": [], "types": []}
            samples.append(dict(case=case, sizes=sizes, accepted=accepted, **sample))
    return {
        "sdk": openai.__version__,
        "calls": calls,
        "uploads": uploads,
        "purposes": sorted(get_args(get_type_hints(FileCreateParams)["purpose"])),
        "max_mib": settings.max_upload_mb,
        "samples": samples,
        "internal": await internal(),
    }
