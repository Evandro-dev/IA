from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Union

from app.core.settings import settings


def parse_csv_list(raw: Optional[str]) -> List[str]:
    if not raw:
        return []

    seen = set()
    items: List[str] = []
    for part in str(raw).split(","):
        value = part.strip()
        if not value or value in seen:
            continue
        seen.add(value)
        items.append(value)
    return items


def dedup_string_list(values: Optional[Sequence[Union[str, object]]]) -> List[str]:
    if not values:
        return []

    seen = set()
    items: List[str] = []
    for item in values:
        value = str(item or "").strip()
        if not value or value in seen:
            continue
        seen.add(value)
        items.append(value)
    return items


def resolve_vector_store_ids(raw: Optional[str] = None) -> List[str]:
    from_query = parse_csv_list(raw)
    if from_query:
        return from_query

    return dedup_string_list(getattr(settings, "OPENAI_VECTOR_STORE_IDS", []) or [])


def build_user_location(
    *,
    city: Optional[str] = None,
    country: Optional[str] = None,
    region: Optional[str] = None,
    timezone: Optional[str] = None,
) -> Optional[Dict[str, str]]:
    payload = {
        "type": "approximate",
        "city": str(city or "").strip(),
        "country": str(country or "").strip(),
        "region": str(region or "").strip(),
        "timezone": str(timezone or "").strip(),
    }

    if not any(payload[key] for key in ("city", "country", "region", "timezone")):
        return None

    return {key: value for key, value in payload.items() if value}


def normalize_instructions(value: Optional[Union[str, List[str]]]) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, list):
        return "\n".join(str(item) for item in value)
    return str(value)


__all__ = [
    "parse_csv_list",
    "dedup_string_list",
    "resolve_vector_store_ids",
    "build_user_location",
    "normalize_instructions",
]
