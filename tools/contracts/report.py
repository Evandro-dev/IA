"""Local reports derived from one deterministic JSON result."""

import re
import tempfile
from html import escape
from pathlib import Path

from .runtime import CACHE
from .snapshots import decode, encode, read, require, revision

REPORTS = CACHE / "reports"
STATUS = {
    "confirmed": "Confirmado",
    "review": "Revisar",
    "pass": "Verificado na amostra",
    "block": "Bloqueio",
    "info": "Informativo",
}
KIND = {
    "additive": "Aditiva",
    "breaking": "Incompatível",
    "structural": "Estrutural",
    "deprecation": "Depreciação",
    "informational": "Informativa",
    "behavioral": "Documental",
    "indeterminate": "Indeterminada",
}
CASES = {
    "pdf": "Documento",
    "sum": "Soma",
    "reuse": "Biblioteca",
    "single_limit": "Documento no limite exclusivo",
    "below_limit": "Um byte abaixo do limite",
    "sum_limit": "Biblioteca na soma máxima",
    "above_sum": "Um byte acima da soma máxima",
    "small": "Controle",
    "over_local": "Acima da cota por tarefa",
    "image": "Imagem",
    "tool": "Interpretador",
}
STREAM_NAMES = {
    "normal": "Texto com UTF-8 fragmentado e atividade",
    "refusal": "Recusa",
    "recovery": "Recuperação de contexto",
    "partial": "Interrupção após texto parcial",
    "interrupted": "Interrupção sem resposta",
    "incomplete": "Resposta incompleta",
    "timeout": "Tempo esgotado",
    "credentials": "Credencial inválida",
    "quota": "Saldo indisponível",
    "rate_limit": "Limite de chamadas",
    "transient": "Falha transitória",
    "abort": "Cancelamento",
}
PRIVATE = re.compile(
    rb"sk-(?:proj-)?[A-Za-z0-9_-]{24,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|"
    rb"(?:postgres(?:ql)?|rediss?)://|bearer\s+[A-Za-z0-9_.-]{8,}|"
    rb"(?:api_key|client_secret|password)\s*=\s*\S+|\b[a-z]:[\\/]|/Users/|/home/",
    re.IGNORECASE,
)


def folder(candidate):
    return REPORTS / (revision(candidate) if candidate else "offline")


def summary(data):
    counts = [c["status"] for c in data["checks"]]
    return (
        f"{len(data['evidence']['calls'])} chamadas diretas · "
        f"divergências confirmadas {counts.count('confirmed')} · "
        f"em revisão {counts.count('review')} · "
        + ("há bloqueios" if data["blocked"] else "sem bloqueio nas provas executadas")
    )


def verdict(value):
    return "verificado" if value else "falhou"


def details(evidence):
    types, exchange = evidence["types"], evidence["exchange"]
    provider = evidence["provider"]
    events = provider["events"]
    tests = exchange["coordinator"]
    yield (
        "Contratos internos",
        [
            "Declarações geradas · " + verdict(types["matches"]),
            "TypeScript sem emissão · "
            + (verdict(types["compiled"]) if types["matches"] else "não executado"),
            "SHA-256 esperado · " + types["sha256"],
            *["Diagnóstico do compilador · " + code for code in types["diagnostics"]],
            "Projeção de FileView em id e nome · " + verdict(exchange["zod"]["projected"]),
            "Primeira mensagem e continuação com validação Pydantic · "
            + verdict(tests["normal"]["valid"] and tests["next"]["valid"]),
            "Recuperação pelo mesmo request_id após perda da conexão · "
            + verdict(tests["reconcile"]["valid"]),
        ],
        [],
    )
    yield (
        "Streaming do servidor ao navegador",
        [
            f"{STREAM_NAMES[name]} · {verdict(row['valid'] and row['consumed'])} · "
            f"{' → '.join(row['events'])} · tentativas reservadas {row['attempts']}"
            for name, row in sorted(exchange["producer"].items())
        ],
        [],
    )
    yield (
        "Eventos e arquivos do provedor",
        [
            (
                f"Tipos de evento · SDK {events['sdk']} · OpenAPI {events['spec']} · "
                f"nomes tratados explicitamente {len(events['consumed'])}"
            ),
            f"Somente no SDK {len(events['only_sdk'])} · somente na referência {len(events['only_spec'])}",
            "O inventário compara nomes de eventos. Um evento sem tratamento pode ser irrelevante para o Orion.",
            "Reuso de referência válida · " + verdict(provider["static"].get("reused")),
            "Reenvio simulado após expiração · " + verdict(provider["static"].get("refreshed")),
            "Interrupção após alteração dos bytes locais · "
            + verdict(provider["static"].get("protected")),
        ],
        [],
    )


def sections(data):
    base, evidence = data["baseline"], data["evidence"]
    yield (
        "Referência e alcance",
        [
            f"OpenAPI {base['openapi']} · distribuição {base['version']} · SDK Python {evidence['sdk']}",
            (
                f"{data['paths']} caminhos externos · {data['operations']} operações externas · "
                f"{evidence['internal']['operations']} operações internas"
            ),
            base["url"],
            "SHA-256 " + base["sha256"],
            f"Coleta UTC {base['retrieved_at']} · formato do relatório v{data['format']}",
            (
                "Amostras sintéticas em memória. Sem banco, credenciais ou chamadas reais à OpenAI. "
                "Os resultados se limitam aos caminhos examinados."
            ),
        ],
        [],
    )
    for row in data["checks"]:
        yield (
            f"{row['id']} · {row['title']}",
            [
                (
                    ("Severidade alta · " if row["severity"] == "high" else "Severidade média · ")
                    + (
                        "confiança alta na evidência local"
                        if row["confidence"] == "high"
                        else "impacto sujeito a revisão"
                    )
                )
                if row["severity"] != "none"
                else "Verificação restrita à amostra executada.",
                "Observado — " + row["observed"],
                "Esperado — " + row["expected"],
                "Impacto potencial — " + row["impact"],
                "Ação — " + row["recommendation"],
                " · ".join(row["files"]),
                row["reference"],
            ],
            [STATUS[row["status"]]],
        )
    if data["format"] >= 2:
        yield from details(evidence)
    comparison = data["comparison"]
    if comparison:
        target, changes = comparison["candidate"], comparison["changes"]
        yield (
            "Comparação com candidata",
            [
                f"oasdiff {comparison['version']} · {len(changes)} registros · base → candidata",
                target["url"],
                "SHA-256 " + target["sha256"],
                *comparison["prose"],
                *[
                    f"{STATUS[c['decision']]} · {KIND[c['kind']]} · {c['operation'] or 'Documento'} · "
                    f"{c['rule']} {c['field'] or ''}".rstrip()
                    for c in changes
                ],
                (
                    "Uma alteração incompatível sem uso comprovado não bloqueia o Orion. "
                    "Revisar manualmente comportamentos e consumidores antes da promoção."
                ),
            ],
            [],
        )
    yield (
        "Preparação de anexos para o transporte simulado",
        [
            f"{CASES[s['case']]} · {' + '.join(f'{n:_}'.replace('_', '.') for n in s['sizes'])} bytes → "
            f"{', '.join(s['types']) or ('via ferramenta' if s['accepted'] else 'recusado pelo Orion')}"
            for s in evidence["samples"]
        ],
        [],
    )
    yield (
        "Controles locais",
        [
            f"{evidence['internal_tests']} testes de contrato · falhas em "
            + (", ".join(evidence["failed_tests"]) or "nenhum teste"),
            *[
                f"{key} · {'verificado' if value else 'falhou'}"
                for key, value in sorted(data["safeguards"].items())
            ],
        ],
        [],
    )
    yield (
        "Inventário de chamadas",
        [
            f"{call['sdk']} · {call['operation'] or 'sem mapeamento'} · {call['signature']} · "
            f"{STATUS[call['decision']]} · {call['file']}:{call['line']}"
            for call in evidence["calls"]
        ]
        + [
            "bound indica compatibilidade de assinatura. Valores e comportamento remoto exigem provas próprias."
        ],
        [],
    )


def markdown(data):
    lines = ["# Orion Contract Auditor", "", summary(data)]
    for title, entries, badges in sections(data):
        lines.extend(["", "## " + title, ""])
        lines.extend("**" + b + "**" for b in badges)
        lines.extend("- " + line for line in entries)
    return "\n".join(lines) + "\n"


def html(data):
    parts = [
        """<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Orion · Auditoria de contratos</title>
<style>
:root{color-scheme:light dark;--line:#8895a650;--accent:light-dark(#105c5f,#77d9cf)}
body{margin:4vw auto;max-width:900px;padding:16px;font:16px/1.55 system-ui;overflow-wrap:anywhere}
header{color:var(--accent);font-weight:700;letter-spacing:.12em;font-size:14px}
nav{border:1px solid var(--line);border-radius:13px;margin:24px 0;overflow:hidden}
nav a{display:flex;align-items:center;gap:14px;padding:13px 17px;color:inherit;text-decoration:none}
nav a+a{border-top:1px solid var(--line)}nav a:hover,nav a:focus-visible{background:#8895a61c}
nav small{color:var(--accent);font:13px monospace;white-space:nowrap}
nav span{margin-left:auto;font-size:14px;color:var(--accent)}
@media (max-width:600px){nav a{flex-wrap:wrap;gap:5px}nav strong{order:3;width:100%}}
section:target{border-top:3px solid var(--accent)}
h1{font-size:clamp(27px,5vw,44px);margin:10px 0;letter-spacing:-.04em}
section{border-top:1px solid var(--line);margin:28px 0;padding-top:16px}
h2{margin:5px 0 12px;font-size:21px;letter-spacing:-.02em}
p{margin:.5em 0}b{display:inline-block;border:1px solid currentColor;font-size:13px;
border-radius:20px;padding:3px 10px;color:var(--accent)}b[data-result=Confirmado]{color:light-dark(#a83d19,#ffac8f)}
@media print{section{break-inside:avoid}body{font-size:12px}}
</style><header>ORION &nbsp; / &nbsp; DESENVOLVIMENTO</header><h1>Auditoria de contratos</h1>""",
        "<p>" + escape(summary(data)) + "</p>",
        "<nav aria-label='Resultados por regra'>",
    ]
    for idx, row in enumerate(data["checks"], 1):
        parts.append(
            f'<a href="#r{idx}"><small>{escape(row["id"])}</small>'
            f"<strong>{escape(row['title'])}</strong><span>{STATUS[row['status']]} →</span></a>"
        )
    parts.append("</nav>")
    reference, *content = sections(data)
    for idx, (title, entries, badges) in enumerate([*content, reference], 1):
        parts.append(f'<section id="r{idx}">')
        parts.extend(f'<b data-result="{escape(b)}">{escape(b)}</b>' for b in badges)
        parts.append("<h2>" + escape(title) + "</h2>")
        parts.extend("<p>" + escape(line) + "</p>" for line in entries)
        parts.append("</section>")
    return "\n".join(parts) + "</html>\n"


def render(candidate, formats, data=None):
    directory = folder(candidate)
    require(not directory.is_symlink() and not directory.is_junction())
    if data is None:
        data = decode(read(directory / "report.json", 8 * 1024**2))
    require(data["format"] in (1, 2))
    raw = encode(data)
    require(not PRIVATE.search(raw), "Exportação suspensa por possível informação privada.")
    outputs = {
        "json": lambda: raw,
        "md": lambda: markdown(data).encode(),
        "html": lambda: html(data).encode(),
    }
    require(formats and set(formats) <= outputs.keys(), "Formato inválido.")
    directory.mkdir(exist_ok=True, parents=True, mode=0o700)
    with tempfile.TemporaryDirectory(dir=directory) as tmp:
        for ext in formats:
            (Path(tmp) / f"report.{ext}").write_bytes(outputs[ext]())
        for path in Path(tmp).iterdir():
            path.replace(directory / path.name)
    return directory
