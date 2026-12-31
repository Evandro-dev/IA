"""Map direct client calls to operations, independent of operationId and beta variants."""

import ast
import inspect
from pathlib import Path

from .runtime import BACKEND, ROOT

ENDPOINTS = {
    "responses.create": "POST /responses",
    "responses.retrieve": "GET /responses/{response_id}",
    "responses.delete": "DELETE /responses/{response_id}",
    "conversations.create": "POST /conversations",
    "conversations.delete": "DELETE /conversations/{conversation_id}",
    "conversations.items.list": "GET /conversations/{conversation_id}/items",
    "conversations.items.delete": "DELETE /conversations/{conversation_id}/items/{item_id}",
    "uploads.create": "POST /uploads",
    "uploads.parts.create": "POST /uploads/{upload_id}/parts",
    "uploads.complete": "POST /uploads/{upload_id}/complete",
    "uploads.cancel": "POST /uploads/{upload_id}/cancel",
    "files.create": "POST /files",
    "files.delete": "DELETE /files/{file_id}",
    "files.with_streaming_response.content": "GET /files/{file_id}/content",
    "containers.create": "POST /containers",
    "containers.delete": "DELETE /containers/{container_id}",
    "containers.files.create": "POST /containers/{container_id}/files",
    "containers.files.list": "GET /containers/{container_id}/files",
    "containers.files.delete": "DELETE /containers/{container_id}/files/{file_id}",
    "containers.files.content.with_streaming_response.retrieve": "GET /containers/{container_id}/files/{file_id}/content",
}


def signature(client, name, node):
    if any(isinstance(arg, ast.Starred) for arg in node.args) or any(
        kw.arg is None for kw in node.keywords
    ):
        return "indeterminate"
    try:
        for attribute in name.split("."):
            client = getattr(client, attribute)
        method = inspect.signature(client)
    except AttributeError:
        return "missing"
    except ValueError, TypeError:
        return "indeterminate"
    try:
        method.bind(*([None] * len(node.args)), **{kw.arg: None for kw in node.keywords if kw.arg})
    except TypeError:
        return "invalid"
    return "bound"


def scan(client, source, file):
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.Call):
            continue
        fn = node.func
        parts = []
        while isinstance(fn, ast.Attribute):
            parts.append(fn.attr)
            fn = fn.value
        if isinstance(fn, ast.Name) and fn.id == "client" and parts:
            name = ".".join(reversed(parts))
            status = signature(client, name, node)
        elif (
            isinstance(fn, ast.Name)
            and fn.id == "getattr"
            and node.args
            and isinstance(node.args[0], ast.Name)
            and node.args[0].id == "client"
        ):
            name, status = "getattr", "indeterminate"
        else:
            continue
        yield {
            "file": file,
            "line": node.lineno,
            "sdk": name,
            "operation": ENDPOINTS.get(name),
            "signature": status,
            "keywords": sorted(kw.arg for kw in node.keywords if kw.arg),
        }


def inventory(client):
    calls = []
    for path in sorted((BACKEND / "app/ai").rglob("*.py")):
        calls.extend(scan(client, path.read_text("utf8"), path.relative_to(ROOT).as_posix()))
    return sorted(calls, key=lambda call: (call["file"], call["line"]))


def location(relative, marker):
    path = Path("backend/app") / relative
    return source_line(path, marker)


def source_line(path, marker):
    path = Path(path)
    lines = (ROOT / path).read_text("utf8").splitlines()
    number = next((i for i, line in enumerate(lines, 1) if marker in line), None)
    return f"{path.as_posix()}:{number}" if number else path.as_posix()


def consumed_events():
    tree = ast.parse((BACKEND / "app/services/ai/stream.py").read_text("utf8"))
    return {
        token.value
        for expr in ast.walk(tree)
        if isinstance(expr, ast.Compare)
        and isinstance(expr.left, ast.Name)
        and expr.left.id == "kind"
        for token in ast.walk(expr)
        if isinstance(token, ast.Constant)
        and isinstance(token.value, str)
        and (token.value.startswith("response.") or token.value == "error")
    }
