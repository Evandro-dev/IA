from __future__ import annotations

from typing import Any, Dict, List, Optional

from ..annotations import trim_preview
from ..serializers import clean_text, to_plain_data


def annotation_source(annotation: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    ann_type = clean_text(annotation.get("type")).lower()
    if not ann_type:
        return None

    if ann_type == "url_citation":
        url = str(annotation.get("url") or "").strip()
        title = str(annotation.get("title") or "").strip()
        return {
            "id": f"url:{url or title or 'citation'}",
            "type": "url",
            "label": title or url or "Fonte web",
            "title": title or None,
            "url": url or None,
            "snippet": annotation.get("context_snippet"),
            "start_index": annotation.get("start_index"),
            "end_index": annotation.get("end_index"),
            "origins": ["annotation"],
        }

    if ann_type == "container_file_citation":
        file_id = str(annotation.get("file_id") or "").strip()
        filename = str(annotation.get("filename") or "").strip()
        return {
            "id": f"file:{file_id or filename or 'citation'}",
            "type": "file",
            "label": filename or file_id or "Arquivo citado",
            "filename": filename or None,
            "file_id": file_id or None,
            "container_id": annotation.get("container_id"),
            "snippet": annotation.get("context_snippet"),
            "start_index": annotation.get("start_index"),
            "end_index": annotation.get("end_index"),
            "origins": ["annotation"],
        }

    if ann_type == "file_path":
        file_id = str(annotation.get("file_id") or "").strip()
        return {
            "id": f"path:{file_id or annotation.get('index') or 'file'}",
            "type": "file_path",
            "label": file_id or "Arquivo gerado",
            "file_id": file_id or None,
            "index": annotation.get("index"),
            "origins": ["annotation"],
        }

    return {
        "id": f"{ann_type}:{annotation.get('start_index') or annotation.get('index') or 'item'}",
        "type": ann_type,
        "label": ann_type.replace("_", " "),
        "origins": ["annotation"],
    }


def register_source(bucket: Dict[str, Dict[str, Any]], source: Dict[str, Any]) -> None:
    source_id = str(source.get("id") or "").strip()
    if not source_id:
        source_id = f"{source.get('type') or 'source'}:{len(bucket)}"
        source["id"] = source_id

    existing = bucket.get(source_id)
    if not existing:
        bucket[source_id] = source
        return

    for key, value in source.items():
        if value in (None, "", [], {}):
            continue
        if key == "origins":
            incoming = value if isinstance(value, list) else [value]
            existing_origins = existing.get("origins") or []
            if not isinstance(existing_origins, list):
                existing_origins = [existing_origins]
            existing["origins"] = list(dict.fromkeys([*existing_origins, *incoming]))
            continue
        if key == "queries":
            incoming = value if isinstance(value, list) else [value]
            existing_queries = existing.get("queries") or []
            if not isinstance(existing_queries, list):
                existing_queries = [existing_queries]
            existing["queries"] = list(dict.fromkeys([*existing_queries, *incoming]))
            continue
        if key == "snippet":
            if not existing.get("snippet"):
                existing["snippet"] = value
            continue
        if existing.get(key) in (None, "", [], {}):
            existing[key] = value


def source_origins(source: Dict[str, Any]) -> List[str]:
    raw_origins = source.get("origins") or []
    if not isinstance(raw_origins, list):
        return []
    return [clean_text(origin).lower() for origin in raw_origins if clean_text(origin)]


def collect_sources(output_items: List[Dict[str, Any]], annotations: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    bucket: Dict[str, Dict[str, Any]] = {}

    for annotation in annotations:
        if not isinstance(annotation, dict):
            continue
        source = annotation_source(annotation)
        if source:
            register_source(bucket, source)

    for item in output_items:
        if not isinstance(item, dict):
            continue
        item_type = str(item.get("type") or "").strip()

        if item_type == "web_search_call":
            action = item.get("action") or {}
            if not isinstance(action, dict):
                action = {}
            queries = []
            raw_queries = action.get("queries") or []
            if not isinstance(raw_queries, list):
                raw_queries = [raw_queries]
            for entry in raw_queries:
                if isinstance(entry, dict):
                    query_text = str(entry.get("query") or "").strip()
                else:
                    query_text = str(entry or "").strip()
                if query_text:
                    queries.append(query_text)

            for raw_source in action.get("sources") or []:
                source = to_plain_data(raw_source)
                if not isinstance(source, dict):
                    continue
                url = str(source.get("url") or "").strip()
                if not url:
                    continue
                register_source(
                    bucket,
                    {
                        "id": f"url:{url}",
                        "type": "url",
                        "label": str(source.get("title") or "").strip() or url,
                        "title": str(source.get("title") or "").strip() or None,
                        "url": url,
                        "snippet": trim_preview(source),
                        "queries": queries,
                        "origins": ["web_search"],
                    },
                )

        if item_type == "file_search_call":
            results = item.get("results") or []
            if not isinstance(results, list):
                results = []
            for result in results:
                raw = to_plain_data(result)
                if not isinstance(raw, dict):
                    continue

                file_id = str(raw.get("file_id") or "").strip()
                filename = str(raw.get("filename") or "").strip()
                register_source(
                    bucket,
                    {
                        "id": f"file:{file_id or filename or len(bucket)}",
                        "type": "file",
                        "label": filename or file_id or "Resultado de arquivo",
                        "filename": filename or None,
                        "file_id": file_id or None,
                        "score": raw.get("score"),
                        "snippet": trim_preview(raw),
                        "origins": ["file_search"],
                    },
                )

    return list(bucket.values())


__all__ = [
    "annotation_source",
    "collect_sources",
    "register_source",
    "source_origins",
]
