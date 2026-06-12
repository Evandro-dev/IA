from __future__ import annotations

from typing import Any, Dict, Optional

RESPONSE_EVENT_KEYS = {"output", "conversation", "id", "status", "model"}


def clean_text(value: Any) -> str:
    return str(value or "").strip()


def conversation_id_from_response(response_obj: Any) -> Optional[str]:
    if response_obj is None:
        return None

    if isinstance(response_obj, dict):
        conversation = response_obj.get("conversation")
    else:
        conversation = getattr(response_obj, "conversation", None)
    if conversation is None:
        return None

    if isinstance(conversation, str):
        return conversation

    if isinstance(conversation, dict):
        cid = conversation.get("id")
        return str(cid) if cid else None

    cid = getattr(conversation, "id", None)
    return str(cid) if cid else None


def to_plain_data(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value

    if isinstance(value, dict):
        return {str(key): to_plain_data(item) for key, item in value.items()}

    if isinstance(value, (list, tuple, set)):
        return [to_plain_data(item) for item in value]

    dump = getattr(value, "model_dump", None)
    if callable(dump):
        try:
            return to_plain_data(dump(mode="python"))
        except TypeError:
            return to_plain_data(dump())
        except Exception:
            pass

    data = getattr(value, "__dict__", None)
    if isinstance(data, dict):
        return {
            str(key): to_plain_data(item)
            for key, item in data.items()
            if not str(key).startswith("_")
        }

    return str(value)


def response_obj_from_event(data: Any) -> Any:
    if data is None:
        return None

    if isinstance(data, dict):
        response_obj = data.get("response")
        if response_obj is not None:
            return response_obj
        if any(key in data for key in RESPONSE_EVENT_KEYS):
            return data
        return None

    response_obj = getattr(data, "response", None)
    if response_obj is not None:
        return response_obj

    if getattr(data, "id", None) is not None and (
        getattr(data, "output", None) is not None or getattr(data, "status", None) is not None
    ):
        return data

    return None


def extract_output_item(data: Any) -> Optional[Dict[str, Any]]:
    if data is None:
        return None

    if isinstance(data, dict):
        item = data.get("item")
        if item is None and any(key in data for key in ("type", "status", "role", "content")):
            item = data
    else:
        item = getattr(data, "item", None)
        if item is None and getattr(data, "type", None):
            item = data

    plain = to_plain_data(item)
    return plain if isinstance(plain, dict) else None


def extract_annotation(data: Any) -> Optional[Dict[str, Any]]:
    if data is None:
        return None

    if isinstance(data, dict):
        annotation = data.get("annotation", data)
        item_id = data.get("item_id")
        content_index = data.get("content_index")
        annotation_index = data.get("annotation_index")
    else:
        annotation = getattr(data, "annotation", None)
        item_id = getattr(data, "item_id", None)
        content_index = getattr(data, "content_index", None)
        annotation_index = getattr(data, "annotation_index", None)

    plain = to_plain_data(annotation)
    if not isinstance(plain, dict):
        return None

    if item_id is not None:
        plain.setdefault("item_id", item_id)
    if content_index is not None:
        plain.setdefault("content_index", content_index)
    if annotation_index is not None:
        plain.setdefault("annotation_index", annotation_index)
    return plain


def serialize_response_event(data: Any) -> Optional[Dict[str, Any]]:
    if isinstance(data, dict):
        response_obj = response_obj_from_event(data)
        if response_obj is not None and response_obj is not data:
            plain = to_plain_data(response_obj)
            if isinstance(plain, dict):
                return {
                    "response_id": plain.get("response_id") or plain.get("id"),
                    "conversation_id": plain.get("conversation_id")
                    or conversation_id_from_response(plain),
                    "status": plain.get("status"),
                    "model": plain.get("model"),
                }

        response_id = data.get("response_id") or data.get("id")
        conversation_id = data.get("conversation_id") or conversation_id_from_response(data)
        status = data.get("status")
        model = data.get("model")

        if response_id or conversation_id or status or model:
            return {
                "response_id": response_id,
                "conversation_id": conversation_id,
                "status": status,
                "model": model,
            }
        return data

    response_obj = response_obj_from_event(data)
    if response_obj is None:
        return None

    response_plain = to_plain_data(response_obj)
    if isinstance(response_plain, dict):
        return {
            "response_id": response_plain.get("id"),
            "conversation_id": conversation_id_from_response(response_plain),
            "status": response_plain.get("status"),
            "model": response_plain.get("model"),
        }

    return None


__all__ = [
    "clean_text",
    "conversation_id_from_response",
    "extract_annotation",
    "extract_output_item",
    "response_obj_from_event",
    "serialize_response_event",
    "to_plain_data",
]
