from uuid import UUID

import app.db.repositories.runs as store
from app.ai.catalog import MODES
from app.core.principal import Principal
from app.core.runtime import Runtime
from app.domain.exceptions import missing
from app.domain.files import MAX_DOCUMENT_BYTES


async def lookup(rt: Runtime, user: Principal, request_id: UUID):
    async with rt.db() as db:
        row = await store.by_request(db, user.id, request_id)
        if not row or not row.conversation_id or await store.removed_at(db, row.conversation_id):
            raise missing()
        return {"id": row.conversation_id, "state": row.status}


async def usage(rt: Runtime, user: Principal):
    async with rt.db() as db:
        rows = await store.usage(db, user.id)
        return [dict(row) for row in rows.mappings()]


def capabilities(rt: Runtime, user: Principal):
    cfg = rt.cfg
    return {
        "enabled": cfg.openai_enabled or cfg.simulated,
        "provider": "mock" if cfg.simulated else "openai" if cfg.openai_enabled else "disabled",
        "models": {mode: model.id for mode, (model, _) in MODES.items()},
        "web": cfg.openai_web_search,
        "code": cfg.openai_code_interpreter,
        "image": cfg.openai_image_generation,
        "file_search": bool(cfg.openai_vector_store_ids and user.identity.admin),
        "max_mb": cfg.max_upload_mb,
        "max_document_bytes": MAX_DOCUMENT_BYTES if cfg.openai_enabled else None,
    }
