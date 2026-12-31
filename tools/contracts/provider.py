"""Offline checks for provider events, costs and upload-on-demand behavior."""

import tempfile
from contextlib import ExitStack
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Annotated, get_args, get_origin
from unittest.mock import MagicMock, patch
from uuid import uuid4

from app.ai.catalog import MODES
from app.core.config import settings
from app.core.runtime import Runtime
from app.domain.exceptions import Fault
from app.services.storage import objects, transfers
from openai.types.responses import ResponseStreamEvent

from .snapshots import digest
from .streaming import ID


def events():
    union = ResponseStreamEvent
    if get_origin(union) is Annotated:
        union = get_args(union)[0]
    return sorted(
        {
            value
            for event in get_args(union)
            for value in get_args(event.model_fields["type"].annotation)
        }
    )


def catalog():
    return {
        key: {
            "id": model.id,
            "effort": effort,
            "window": model.window,
            "short": model.estimate(1000, 0, 0, 0),
            "long": model.estimate(300_000, 0, 0, 0),
            "cached_long": model.estimate(300_000, 100_000, 10_000, 100),
        }
        for key, (model, effort) in MODES.items()
    }


def gif(animated):
    # Two tiny, independently decodable frames, one black and one white.
    header = bytes.fromhex("474946383961 01000100 800000 000000 ffffff")
    frame = bytes.fromhex("21f904000a000000 2c000000000100010000 0202")
    first = frame + bytes.fromhex("440100")
    second = frame + bytes.fromhex("4c0100") if animated else b""
    return header + first + second + b";"


async def transfer(folder, animated):
    cfg = settings.model_copy(update={"objects_dir": folder})
    rt = Runtime(cfg, MagicMock(), None, MagicMock())
    row = objects.local_file(cfg, ID, "fixture.gif", "image/gif", ID)
    payload = gif(animated)
    row.id, row.digest, row.size = uuid4(), digest(payload), len(payload)
    path = objects.folder(cfg, ID) / row.digest
    path.write_bytes(payload)
    with ExitStack() as stack:
        stack.enter_context(patch.object(transfers.store, "lock_transfer", return_value=row))
        stack.enter_context(patch.object(transfers, "notice"))
        sender = stack.enter_context(patch.object(transfers, "upload", return_value="file_test"))
        try:
            await transfers.prepare(rt, [row])
        except Fault as exc:
            if exc.status != 415:
                raise
            return {
                "sent": sender.await_count != 0,
                "blocked": exc.code == "gif" and path.read_bytes() == payload,
            }
        sent = sender.await_count == 1
        await transfers.prepare(rt, [row])
        reused = sender.await_count == 1
        row.remote_expires_at = datetime.now(UTC) - timedelta(seconds=5)
        await transfers.prepare(rt, [row])
        refreshed = (
            sender.await_count == 2 and path.read_bytes() == payload and row.expires_at is None
        )
        row.remote_expires_at = datetime.now(UTC) - timedelta(seconds=5)
        path.write_bytes(payload + b"changed")
        try:
            await transfers.prepare(rt, [row])
        except Fault as exc:
            protected = exc.code == "integrity" and sender.await_count == 2
        else:
            protected = False
    return {"sent": sent, "reused": reused, "refreshed": refreshed, "protected": protected}


async def inspect_provider():
    with tempfile.TemporaryDirectory() as directory:
        return {
            "events": events(),
            "catalog": catalog(),
            "static": await transfer(Path(directory), False),
            "animated": await transfer(Path(directory), True),
        }
