"""Tie oasdiff changes to Orion operations. Only direct local evidence blocks."""

import io
import os
import re
import tarfile
import tempfile
from pathlib import Path

from .runtime import AuditError, run
from .snapshots import decode, operations, pointer, require
from .sources import VERSION, archive


def changelog(before, after):
    # Execute only the binary read from the same verified bytes, in an empty directory.
    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp)
        binary = directory / ("oasdiff.exe" if os.name == "nt" else "oasdiff")
        with tarfile.open(fileobj=io.BytesIO(archive()), mode="r:gz") as bundle:
            member = bundle.getmember(binary.name)
            require(member.isfile() and 0 < member.size <= 100 * 1024**2)
            file = bundle.extractfile(member)
            if file is None:
                raise AuditError("Binário ausente.")
            binary.write_bytes(file.read())
        binary.chmod(0o700)
        (directory / "base.json").write_bytes(before.raw)
        (directory / "candidate.json").write_bytes(after.raw)
        raw = run(
            [
                binary,
                "changelog",
                "base.json",
                "candidate.json",
                "--allow-external-refs=false",
                "--format",
                "json",
            ],
            directory,
            "Falha de execução do oasdiff.",
            limits={"GOMAXPROCS": "2", "GOMEMLIMIT": "240MiB", "GOGC": "50"},
        )
    changes = decode(raw)
    require(isinstance(changes, list), "Formato desconhecido no oasdiff.")
    return changes


def reachable(doc, node):
    """Follow local references once. Do not recursively expand cycles."""
    pending = [node]
    seen = set()
    while pending:
        item = pending.pop()
        if isinstance(item, list):
            pending.extend(item)
        if isinstance(item, dict):
            ref = item.get("$ref")
            if ref and ref not in seen:
                require(len(seen) < 10000, "Grafo de referências acima do limite.")
                seen.add(ref)
                pending.append(pointer(doc, ref))
            pending.extend(item.values())
    return seen


def fields(doc, op):
    """Top-level request fields proven by a direct object schema (also composed with allOf)."""
    media = op.get("requestBody", {}).get("content", {})
    root = media.get("application/json", media.get("multipart/form-data", {})).get("schema", {})
    if not root:
        return None
    props, required, visited = set(), set(), set()
    pending = [root]
    while pending:
        node = pending.pop()
        if not isinstance(node, dict) or "oneOf" in node or "anyOf" in node:
            return None
        if "$ref" in node and node["$ref"] not in visited:
            visited.add(node["$ref"])
            pending.append(pointer(doc, node["$ref"]))
        pending.extend(node.get("allOf", []))
        props.update(node.get("properties", {}))
        required.update(node.get("required", []))
    return props, required


def query_names(doc, key):
    method, path = key.split(" ", 1)
    item = doc["paths"][path]
    names = set()
    for group in (item, item[method.lower()]):
        for param in group.get("parameters", []):
            if "$ref" in param:
                param = pointer(doc, param["$ref"])
            if param.get("in") == "query":
                names.add(param["name"])
    return names


def normalized(key):
    return re.sub(r"\{[^{}]+\}", "{}", key)


def projections(observations):
    return {
        observations["uploads"]["operation"]: [set(observations["uploads"]["fields"])],
        "POST /responses": [
            set(sample["fields"]) for sample in observations["samples"] if sample["accepted"]
        ],
    }


def classify(rule, level):
    if "deprecated" in rule and "removed" not in rule:
        return "deprecation"
    if level == 3:
        return "breaking"
    if rule.startswith("new-") or rule.endswith("-added"):
        return "additive"
    if any(term in rule for term in ("type", "schema", "content", "enum", "property", "security")):
        return "structural"
    return "informational" if level == 1 else "indeterminate"


def editorial_changes(before, after):
    """Return pointers for documentation-only edits, never untrusted prose or examples."""
    pointers = []
    pending = [(before, after, "#")]
    while pending:
        a, b, path = pending.pop()
        if a == b:
            continue
        if isinstance(a, dict) and isinstance(b, dict):
            for key in a.keys() | b.keys():
                if key in a and key in b and a[key] == b[key]:
                    continue
                if not re.fullmatch(r"[\w_./{}?=&:-]{1,200}", key):
                    return []
                location = path + "/" + key.replace("/", "~1")
                mapping = path.endswith(
                    ("/properties", "/schemas", "/headers", "/content", "/parameters")
                )
                if not mapping and (
                    key in {"example", "examples"}
                    or (
                        key in {"description", "summary"}
                        and all(key not in obj or isinstance(obj[key], str) for obj in (a, b))
                    )
                ):
                    pointers.append(location)
                elif key in a and key in b:
                    pending.append((a[key], b[key], location))
                else:
                    return []
        elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
            pending.extend((x, y, f"{path}/{i}") for i, (x, y) in enumerate(zip(a, b)))
        else:
            return []
    return sorted(pointers)


def compare(before, after, observations):
    old, new = operations(before.doc), operations(after.doc)
    used = {call["operation"] for call in observations["calls"] if call["operation"]}
    evidence = projections(observations)
    prose = editorial_changes(before.doc, after.doc)
    changes = []

    def record(rule, key, kind, *, proof=False, field=None):
        relevant = key in used
        decision = "review" if relevant and kind != "informational" else "info"
        if proof and relevant:
            decision = "block"
        if field is not None:
            require(re.fullmatch(r"[\w.-]{1,128}", field))
        changes.append(
            {
                "rule": rule,
                "operation": key,
                "kind": kind,
                "used": relevant,
                "decision": decision,
                "field": field,
            }
        )

    for entry in changelog(before, after):
        rule = entry["id"]
        require(re.fullmatch("[a-z0-9-]{1,120}", rule) and entry["level"] in (1, 2, 3))
        key = f"{entry.get('operation', '').upper()} {entry.get('path', '')}"
        if key not in old and key not in new:
            key = None
        record(rule, key, classify(rule, entry["level"]))
        if key is None:
            changes[-1]["decision"] = "review"
    for key in sorted(used & old.keys()):
        if key not in new:
            if any(normalized(other) == normalized(key) for other in new):
                record("path-parameter-renamed", key, "structural")
            else:
                record("used-operation-removed", key, "breaking", proof=True)
            continue
        removed = query_names(before.doc, key) - query_names(after.doc, key)
        for field in sorted(removed):
            if any(
                c["operation"] == key and field in c.get("keywords", [])
                for c in observations["calls"]
            ):
                # A keyword alone does not prove that the SDK serialized it.
                record("sdk-query-parameter-removed", key, "breaking", field=field)
        if key in evidence:
            left = fields(before.doc, old[key])
            right = fields(after.doc, new[key])
            if left and right:
                for field in sorted(left[0] - right[0]):
                    if any(field in body for body in evidence[key]):
                        record("sent-property-removed", key, "breaking", field=field, proof=True)
                for field in sorted(right[1] - left[1]):
                    if any(field not in body for body in evidence[key]):
                        record(
                            "missing-new-required-property",
                            key,
                            "breaking",
                            field=field,
                            proof=True,
                        )
        # Cover silent changes in referenced schemas, examples and prose, including cycles.
        for side in ("requestBody", "parameters", "responses"):
            first, last = old[key].get(side), new[key].get(side)
            a, b = reachable(before.doc, first), reachable(after.doc, last)
            if not any(c["operation"] == key for c in changes) and (
                first != last
                or a != b
                or any(pointer(before.doc, r) != pointer(after.doc, r) for r in a)
            ):
                record("inspect-" + side.lower(), key, "behavioral" if prose else "indeterminate")
    if not changes and before.doc != after.doc:
        if prose:
            record("documentation-changed", None, "behavioral")
        else:
            record("unclassified-document-change", None, "indeterminate")
        changes[-1]["decision"] = "review"
    return {
        "tool": "oasdiff",
        "version": VERSION,
        "candidate": after.manifest,
        "prose": prose,
        "changes": sorted(
            changes, key=lambda c: (c["operation"] or "", c["rule"], c["field"] or "")
        ),
    }
