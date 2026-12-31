"""Orion contract rules. A local observation never proves remote acceptance."""

import sys
import tomllib

from .compare import compare
from .coverage import expanded_rules, rule, validate_coverage
from .internal import verify_types
from .runtime import BACKEND, PACKAGE, run
from .snapshots import decode, load, operations, pointer, require
from .usage import location

GUIDE = "https://developers.openai.com/api/docs/guides/file-inputs"
REVIEWED = "2026-12-30"
LIMIT_MB = 50
INTERNAL = "backend/tests/contracts/openapi.json"


def probe():
    data = decode(
        run(
            [sys.executable, "-I", "-B", PACKAGE / "probe.py"],
            BACKEND,
            "Sonda interrompida. Verifique o ambiente do backend e os testes de contrato.",
        )
    )
    lock = tomllib.loads((BACKEND / "uv.lock").read_text("utf8"))
    require(
        any(pkg["name"] == "openai" and pkg["version"] == data["sdk"] for pkg in lock["package"]),
        "Versão do SDK instalado difere do uv.lock.",
    )
    require(data["calls"] and data["purposes"], "Sonda sem inventário de SDK.")
    return data


def upload_purposes(doc, route, media):
    op = doc["paths"][route]["post"]
    schema = op["requestBody"]["content"][media]["schema"]
    if "$ref" in schema:
        schema = pointer(doc, schema["$ref"])
    return schema["properties"]["purpose"]["enum"]


def purpose_status(purpose, sdk, spec):
    if (purpose in sdk) != (purpose in spec):
        return "review"
    return "pass" if purpose in spec else "confirmed"


def oversized(sample):
    if not sample["accepted"] or "input_file" not in sample["types"]:
        return False
    sizes = sample["sizes"]
    limit = LIMIT_MB * 1_000_000
    return max(sizes) >= limit or sum(sizes) > limit


def rules(base, data):
    upload = data["uploads"]
    value = upload["purpose"]
    allowed = upload_purposes(base.doc, "/files", "multipart/form-data")
    status = purpose_status(value, data["purposes"], allowed)
    if status == "pass" and any(c["operation"] == "POST /uploads" for c in data["calls"]):
        status = "review"
    yield rule(
        "OCA-001",
        "Finalidade do envio de arquivos",
        "uploads",
        status,
        [location("ai/files.py", "client.files.create")],
        base.manifest["url"] + "#/paths/~1files/post",
        f"POST /files aceita {', '.join(sorted(allowed))} segundo a especificação.",
        f"O SDK enviou {value} para o transporte local com {upload['size']:,} bytes. ".replace(
            ",", "."
        )
        + f"FileCreateParams.purpose {'inclui' if value in data['purposes'] else 'omite'} esse valor.",
        "Um endpoint incompatível pode rejeitar o arquivo.",
        "Revisar o contrato do endpoint e a finalidade antes de alterar o fluxo.",
    )
    cases = [s for s in data["samples"] if oversized(s)]
    labels = {"pdf": "PDF único", "sum": "soma de PDFs", "reuse": "reuso da biblioteca"}
    examples = ", ".join(labels.get(s["case"], s["case"]) for s in cases) or "nenhum"
    yield rule(
        "OCA-002",
        "Tamanho de documentos em Responses",
        "documents",
        "confirmed" if cases else "pass",
        [
            location("core/config.py", "max_upload_mb:"),
            location("services/ai/runs.py", "max_upload_mb"),
            location("ai/gateway.py", '"input_file"'),
        ],
        GUIDE,
        f"Cada documento abaixo de {LIMIT_MB} MB e soma até {LIMIT_MB} MB. Guia revisto em {REVIEWED}.",
        f"Padrão local de {data['max_mib']} MiB. Exemplos com input_file acima do limite "
        f"aceitos pelo Orion no teste em memória — {examples}.",
        "Um documento já preparado pode ser recusado pelo serviço.",
        "Validar por modalidade antes de preparar anexos, incluindo a soma dos reutilizados.",
    )
    http = data["internal"]
    yield rule(
        "OCA-003",
        "Tipo de mídia do download",
        "http",
        "pass" if http["received"] in http["media"] else "confirmed",
        [location("api/workspace/files.py", "return ManagedStream")],
        INTERNAL,
        "GET /api/v1/files/{id}/content documenta 200 com " + ", ".join(http["media"]) + ".",
        f"Em ASGI, o download de quatro bytes retornou 200 com {http['received']}.",
        "Um cliente gerado pode desserializar bytes como JSON.",
        "Descrever a mídia binária e a disposição do arquivo, mantendo erros separados.",
    )
    yield rule(
        "OCA-004",
        "Envelope de validação HTTP 422",
        "http",
        "pass" if http["actual"] and set(http["actual"]) <= set(http["declared"]) else "confirmed",
        [location("core/exceptions.py", "return problem(422")],
        INTERNAL,
        f"{http['same_422']} operações declaram a mesma resposta com "
        f"{', '.join(http['declared']) or 'campos não especificados'}.",
        f"GET /api/v1/files/invalid retornou 422 com {', '.join(http['actual'])} em ASGI.",
        "O consumidor pode procurar campos errados. A lacuna documental não prova rejeição por JSON Schema.",
        "Tipar o envelope real e revisar os demais endpoints que usam o handler comum.",
    )


def audit(candidate=None):
    base = load()
    other = load(candidate) if candidate else None
    data = probe()
    data["types"] = verify_types()
    endpoints = operations(base.doc)
    for call in data["calls"]:
        call["documented"] = call["operation"] in endpoints
        if call["signature"] in {"missing", "invalid"}:
            call["decision"] = "block"
        elif not call["documented"] or call["signature"] != "bound":
            call["decision"] = "review"
        else:
            call["decision"] = "info"
    checks = [*rules(base, data), *expanded_rules(data)]
    comparison = compare(base, other, data) if other else None
    changes = comparison["changes"] if comparison else []
    safeguards = {
        **validate_coverage(base, data),
        "upload_content": data["uploads"]["intact"] and data["uploads"]["purpose"] == "user_data",
        "upload_expiration": data["uploads"]["expiration"],
        "upload_failure": data["uploads"].get("rejected", False),
        "upload_cancellation": data["uploads"].get("cancelled", False),
        "document_boundaries": all(
            sample["accepted"]
            == (sample["case"] in {"small", "below_limit", "sum_limit", "image", "tool"})
            for sample in data["samples"]
        ),
        "attachment_header": data["internal"]["attachment"],
        "local_size_guard": not next(
            s["accepted"] for s in data["samples"] if s["case"] == "over_local"
        ),
    }
    blocked = (
        any(r["status"] == "confirmed" for r in checks)
        or any(c["decision"] == "block" for c in [*changes, *data["calls"]])
        or bool(data["failed_tests"])
        or not all(safeguards.values())
    )
    return {
        "format": 2,
        "baseline": base.manifest,
        "paths": len(base.doc["paths"]),
        "operations": len(endpoints),
        "checks": checks,
        "evidence": data,
        "safeguards": safeguards,
        "comparison": comparison,
        "blocked": blocked,
    }
