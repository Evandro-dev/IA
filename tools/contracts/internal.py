"""Generate declarations from the versioned Orion API and verify the frontend offline."""

import re
import shutil
import tempfile
from pathlib import Path

from .runtime import BACKEND, PACKAGE, ROOT, AuditError, execute, run
from .snapshots import decode, digest, pointer, read, require

FRONTEND = ROOT / "frontend"
CONTRACTS = FRONTEND / "contracts"
TARGET = CONTRACTS / "orion.d.ts"
GENERATOR = PACKAGE / "generator"
SCHEMA = BACKEND / "tests/contracts/openapi.json"


def node():
    path = shutil.which("node")
    if not path:
        raise AuditError("Instale o Node.js da versão prevista pelo frontend.")
    return path


def internal_schema():
    raw = read(SCHEMA, 4 * 1024**2)
    doc = decode(raw)
    require(
        doc["openapi"].startswith("3.1.")
        and doc["paths"]
        and all(p.startswith(("/api/v1/", "/health/")) for p in doc["paths"]),
        "Referência interna inválida.",
    )
    pending = [doc]
    while pending:
        part = pending.pop()
        if isinstance(part, dict):
            for key, value in part.items():
                if key in {"$ref", "operationRef"}:
                    pointer(doc, value)
                require(
                    key not in {"$id", "$dynamicRef", "$recursiveRef"}, "Referência não suportada."
                )
                pending.append(value)
        elif isinstance(part, list):
            pending.extend(part)
    return raw


def declarations():
    raw = internal_schema()
    output = run(
        [node(), "--permission", f"--allow-fs-read={GENERATOR}", "generate.mjs"],
        GENERATOR,
        "Geração indisponível. Verifique o Node e o npm ci em tools/contracts/generator.",
        payload=raw,
    ).replace(b"\r\n", b"\n")
    require(
        b"export interface paths" in output and b"export interface components" in output,
        "O gerador não produziu os tipos internos esperados.",
    )
    return output


def generate():
    content = declarations()
    require(not CONTRACTS.is_symlink() and not CONTRACTS.is_junction())
    CONTRACTS.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=CONTRACTS) as folder:
        tmp = Path(folder) / TARGET.name
        tmp.write_bytes(content)
        tmp.replace(TARGET)
    return TARGET


def verify_types():
    expected = declarations()
    current = read(TARGET, 8 * 1024**2) if TARGET.is_file() else b""
    # Never ask the compiler to follow imports in an unverified generated file.
    if current != expected:
        return {"matches": False, "sha256": digest(expected), "compiled": False, "diagnostics": []}
    failure = "Compilador indisponível. Verifique as dependências do frontend."
    result = execute(
        [
            node(),
            "node_modules/ts7/bin/tsc",
            "--noEmit",
            "--pretty",
            "false",
            "--project",
            "contracts/tsconfig.json",
        ],
        FRONTEND,
        failure,
        limits={"GOMAXPROCS": "2"},
    )
    errors = re.findall(rb"error (TS\d+):", result.stdout)
    if result.returncode and not errors:
        raise AuditError(failure)
    return {
        "matches": True,
        "sha256": digest(expected),
        "compiled": result.returncode == 0,
        "diagnostics": sorted({code.decode("ascii") for code in errors}),
    }
