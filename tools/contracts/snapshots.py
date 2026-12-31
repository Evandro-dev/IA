"""Public OpenAPI snapshots. Only local JSON pointers can be resolved."""

import hashlib
import json
import math
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .runtime import CACHE, PACKAGE, AuditError

APPROVED = PACKAGE / "references"
CANDIDATES = CACHE / "candidates"
ORIGIN = "https://github.com/openai/openai-openapi"
RAW = "https://raw.githubusercontent.com/openai/openai-openapi"
MAX_SPEC = 16 * 1024**2
METHODS = {"get", "put", "patch", "post", "delete", "options", "head", "trace"}
LICENSE_SHA = "bcba3de214851cce46ed5af42d6698044616eeace887c3231bc7a20474ab639e"


def require(valid, message="Referência inválida ou incompleta."):
    if not valid:
        raise AuditError(message)


def revision(value):
    require(isinstance(value, str) and re.fullmatch("[a-f0-9]{40}", value), "SHA inválido.")
    return value


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path: Path, limit: int):
    require(not path.is_symlink() and not path.is_junction(), "Caminho indireto recusado.")
    with path.open("rb") as source:
        data = source.read(limit + 1)
    require(0 < len(data) <= limit, "Arquivo vazio ou acima do limite.")
    return data


def encode(data):
    return (
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + "\n"
    ).encode()


def decode(data):
    def unique(pairs):
        result = dict(pairs)
        require(len(result) == len(pairs), "Chave JSON duplicada.")
        return result

    def invalid(_):
        raise AuditError("Constante JSON inválida.")

    def finite(value):
        result = float(value)
        require(math.isfinite(result), "Número JSON fora do intervalo.")
        return result

    try:
        return json.loads(
            data.decode("utf8"),
            object_pairs_hook=unique,
            parse_constant=invalid,
            parse_float=finite,
        )
    except (ValueError, RecursionError) as exc:
        raise AuditError("JSON inválido ou profundo demais.") from exc


def pointer(doc, ref):
    require(isinstance(ref, str) and ref.startswith("#/"), "Referência externa recusada.")
    node = doc
    for key in ref[2:].split("/"):
        key = key.replace("~1", "/").replace("~0", "~")
        if isinstance(node, list):
            require(key.isdecimal() and int(key) < len(node), "Referência local inválida.")
            node = node[int(key)]
        else:
            require(isinstance(node, dict) and key in node, "Referência local ausente.")
            node = node[key]
    return node


def operations(doc):
    return {
        f"{method.upper()} {path}": operation
        for path, item in doc["paths"].items()
        for method, operation in item.items()
        if method in METHODS
    }


def validate(doc):
    require(
        isinstance(doc, dict) and doc.get("openapi") in ("3.1.0", "3.1.1", "3.1.2"),
        "Dialeto OpenAPI não homologado.",
    )
    require(isinstance(doc.get("info"), dict))
    require(
        doc.get("jsonSchemaDialect", "https://spec.openapis.org/oas/3.1/dialect/base")
        == "https://spec.openapis.org/oas/3.1/dialect/base",
        "Dialeto JSON Schema não homologado.",
    )
    info = doc["info"]
    require(re.fullmatch(r"[0-9][\w.+-]{0,63}", info.get("version", "")))
    require(info.get("license", {}).get("name") == "MIT", "Revisar a licença da distribuição.")
    require(isinstance(doc.get("components", {}).get("schemas"), dict))
    paths = doc.get("paths")
    require(isinstance(paths, dict) and paths)
    for name, item in paths.items():
        require(re.fullmatch(r"/[a-zA-Z0-9_./{}?=&:-]*", name) and isinstance(item, dict))
    endpoints = operations(doc)
    require(
        endpoints
        and all(
            isinstance(op, dict) and isinstance(op.get("responses"), dict) and op["responses"]
            for op in endpoints.values()
        )
    )

    def walk(node, depth):
        require(depth <= 96, "Documento profundo demais.")
        if isinstance(node, dict):
            for key, value in node.items():
                if key in {"$ref", "operationRef"}:
                    pointer(doc, value)
                require(
                    key not in {"$dynamicRef", "$recursiveRef", "$id", "$schema"},
                    "Resolução não suportada.",
                )
                walk(value, depth + 1)
        elif isinstance(node, list):
            for value in node:
                walk(value, depth + 1)

    walk(doc, 0)


@dataclass(frozen=True)
class Snapshot:
    manifest: dict
    raw: bytes
    doc: dict


def snapshot(raw, sha, committed_at, retrieved_at, state="candidate"):
    revision(sha)
    for date in (committed_at, retrieved_at):
        require(
            datetime.strptime(date, "%Y-%m-%dT%H:%M:%SZ").strftime("%Y-%m-%dT%H:%M:%SZ") == date
        )
    require(0 < len(raw) <= MAX_SPEC)
    doc = decode(raw)
    validate(doc)
    manifest = {
        "publisher": "openai",
        "origin": ORIGIN,
        "url": f"{RAW}/{sha}/openapi.json",
        "commit": sha,
        "committed_at": committed_at,
        "retrieved_at": retrieved_at,
        "format": "json",
        "openapi": doc["openapi"],
        "version": doc["info"]["version"],
        "size": len(raw),
        "sha256": digest(raw),
        "license": "MIT",
        "license_sha256": LICENSE_SHA,
        "ruleset": 1,
        "state": state,
    }
    return Snapshot(manifest, raw, doc)


def load(sha=None):
    directory = APPROVED if sha is None else CANDIDATES / revision(sha)
    require(not directory.is_symlink() and not directory.is_junction())
    manifest = decode(read(directory / "manifest.json", 8192))
    raw = read(directory / "openapi.json", MAX_SPEC)
    require(digest(raw) == manifest["sha256"], "Integridade da especificação comprometida.")
    require(digest(read(directory / "LICENSE", 8192)) == LICENSE_SHA, "Licença inesperada.")
    result = snapshot(
        raw,
        sha or manifest["commit"],
        manifest["committed_at"],
        manifest["retrieved_at"],
        "approved" if sha is None else "candidate",
    )
    require(manifest == result.manifest, "Manifesto inconsistente.")
    return result
