from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import HTTPException

from app.core.settings import settings
from app.utils.ids import short_id

from ....containers_APIs.containers.client import openai_containers_client
from ....containers_APIs.containers_files.client import openai_container_files_client
from ..policy import (
    CI_MEMORY_LIMITS,
    build_code_interpreter_attachment_hints,
    infer_code_interpreter_policy,
    should_infer_code_interpreter_policy,
)


def _normalize_file_ids(file_ids: Optional[List[str]]) -> List[str]:
    seen = set()
    items: List[str] = []
    for file_id in file_ids or []:
        value = str(file_id or "").strip()
        if not value or value in seen:
            continue
        seen.add(value)
        items.append(value)
    return items


def _normalize_container_id(value: Optional[str]) -> Optional[str]:
    raw = str(value or "").strip()
    return raw or None


def _normalize_memory_limit(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None

    raw = str(value).strip().lower()
    if not raw:
        return None
    if raw not in CI_MEMORY_LIMITS:
        raise HTTPException(
            status_code=422,
            detail="ci_memory_limit invalido. Use um destes: 1g, 4g, 16g, 64g.",
        )
    return raw


async def _container_is_active(container_id: str) -> bool:
    try:
        container = await openai_containers_client.retrieve_container(container_id)
    except Exception:
        return False

    status = str(container.get("status") or "").strip().lower()
    if status in {"expired", "deleted"}:
        return False
    return bool(str(container.get("id") or "").strip())


async def _copy_files_to_container(container_id: str, file_ids: List[str]) -> None:
    existing_file_ids = set()
    try:
        response = await openai_container_files_client.list_container_files(
            container_id=container_id,
            limit=100,
            order="desc",
        )
        for item in response.get("data") or []:
            if not isinstance(item, dict):
                continue
            current_file_id = str(item.get("file_id") or item.get("id") or "").strip()
            if current_file_id:
                existing_file_ids.add(current_file_id)
    except Exception:
        existing_file_ids = set()

    for file_id in file_ids:
        if file_id in existing_file_ids:
            continue
        await openai_container_files_client.create_container_file(
            container_id=container_id,
            file_id=file_id,
        )


def _container_name() -> str:
    return f"chat-ci-{short_id(10)}"


async def resolve_code_interpreter_runtime(
    client,
    *,
    ci_enabled: bool,
    file_ids: Optional[List[str]] = None,
    previous_container_id: Optional[str] = None,
    explicit_memory_limit: Optional[str] = None,
    user_text: Optional[str] = None,
    context_text: Optional[str] = None,
    model: Optional[str] = None,
) -> Dict[str, Any]:
    normalized_file_ids = _normalize_file_ids(file_ids)
    normalized_container_id = _normalize_container_id(previous_container_id)
    normalized_memory_limit = _normalize_memory_limit(explicit_memory_limit)
    policy: Optional[Dict[str, Any]] = None
    attachment_hints: List[Dict[str, Any]] = []

    if should_infer_code_interpreter_policy(
        ci_enabled=ci_enabled,
        file_ids=normalized_file_ids,
        previous_container_id=normalized_container_id,
        memory_limit=normalized_memory_limit,
        user_text=user_text,
        context_text=context_text,
    ):
        attachment_hints = await build_code_interpreter_attachment_hints(client, normalized_file_ids)
        policy = await infer_code_interpreter_policy(
            client,
            user_text=user_text,
            context_text=context_text,
            attachment_hints=attachment_hints,
            model=model,
            previous_container_id=normalized_container_id,
        )

    resolved_memory_limit = normalized_memory_limit or (policy or {}).get("memory_limit")
    container_mode = str((policy or {}).get("container_mode") or "auto").strip().lower()
    reuse_container = bool((policy or {}).get("reuse_container"))
    can_create_explicit_container = bool(normalized_file_ids)

    if not ci_enabled:
        return {
            "ci_container": "auto",
            "ci_memory_limit": None,
            "ci_attachments": [],
            "resolved_container_id": None,
            "policy": policy,
            "attachment_hints": attachment_hints,
        }

    if container_mode == "explicit" and reuse_container and normalized_container_id:
        try:
            if await _container_is_active(normalized_container_id):
                if normalized_file_ids:
                    await _copy_files_to_container(normalized_container_id, normalized_file_ids)
                return {
                    "ci_container": normalized_container_id,
                    "ci_memory_limit": None,
                    "ci_attachments": None,
                    "resolved_container_id": normalized_container_id,
                    "policy": policy,
                    "attachment_hints": attachment_hints,
                }
        except Exception:
            pass

    if container_mode == "explicit" and can_create_explicit_container:
        try:
            container_payload = await openai_containers_client.create_container(
                name=_container_name(),
                expires_after={
                    "anchor": "last_active_at",
                    "minutes": int(
                        getattr(settings, "OPENAI_CODE_INTERPRETER_CONTAINER_EXPIRES_AFTER_MINUTES", 20)
                    ),
                },
                file_ids=normalized_file_ids or None,
                memory_limit=resolved_memory_limit or "1g",
            )
            container_id = _normalize_container_id(container_payload.get("id"))
            if container_id:
                return {
                    "ci_container": container_id,
                    "ci_memory_limit": None,
                    "ci_attachments": None,
                    "resolved_container_id": container_id,
                    "policy": policy,
                    "attachment_hints": attachment_hints,
                }
        except Exception:
            pass

    return {
        "ci_container": "auto",
        "ci_memory_limit": resolved_memory_limit,
        "ci_attachments": normalized_file_ids or None,
        "resolved_container_id": normalized_container_id,
        "policy": policy,
        "attachment_hints": attachment_hints,
    }


__all__ = ["resolve_code_interpreter_runtime"]
