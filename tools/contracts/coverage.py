"""Additional evidence after the initial four MVP checks."""

from .snapshots import pointer
from .usage import consumed_events, location, source_line

API = "frontend/src/shared/api/"
CHAT = "frontend/src/features/chat/"


def rule(
    code,
    title,
    category,
    status,
    files,
    reference,
    expected,
    observed,
    impact,
    action,
    severity="high",
):
    return {
        "id": code,
        "title": title,
        "category": category,
        "status": status,
        "severity": severity if status != "pass" else "none",
        "confidence": "review" if status == "review" else "high",
        "files": files,
        "reference": reference,
        "expected": expected,
        "observed": observed,
        "impact": impact if status != "pass" else "Nenhuma divergência na amostra.",
        "recommendation": action if status != "pass" else "Manter o teste de regressão.",
    }


def validate_coverage(base, data):
    exchange, provider = data["exchange"], data["provider"]
    schemas = base.doc["components"]["schemas"]
    sdk = set(provider.pop("events"))
    events = {
        pointer(base.doc, ref["$ref"])["properties"]["type"]["const"]
        for ref in schemas["ResponseStreamEvent"]["anyOf"]
    }
    consumed = consumed_events()
    provider["events"] = {
        "sdk": len(sdk),
        "spec": len(events),
        "consumed": sorted(consumed),
        "unhandled": sorted(events - consumed),
        "only_sdk": sorted(sdk - events),
        "only_spec": sorted(events - sdk),
    }
    efforts = {
        effort for item in schemas["ReasoningEffort"]["anyOf"] for effort in item.get("enum", [])
    }
    parser = exchange["parser"]
    return {
        "generated_types": data["types"]["matches"],
        "typescript": data["types"]["compiled"],
        "zod_examples": all(
            v == (k not in {"nullable", "omitted"}) for k, v in exchange["zod"].items()
        ),
        "producer": all(row["valid"] for row in exchange["producer"].values()),
        "consumer": all(row["consumed"] for row in exchange["producer"].values()),
        "coordinator": all(row["valid"] for row in exchange["coordinator"].values()),
        "incomplete_stream": not parser["noTerminal"]["completed"]
        and not parser["malformed"]["completed"],
        "sdk_events": bool(consumed) and consumed <= sdk,
        "reasoning_efforts": all(
            model["effort"] in efforts for model in provider["catalog"].values()
        ),
        "animated_guard": provider["animated"].get("blocked", False),
        "file_lifecycle": all(
            provider["static"].get(k) for k in ("sent", "protected", "reused", "refreshed")
        ),
    }


def expanded_rules(data):
    client, provider = data["exchange"], data["provider"]
    zod = client["zod"]
    accepted = {"identity": zod["present"], "nullId": zod["nullable"], "withoutId": zod["omitted"]}
    aligned = (
        client["pydantic"] == accepted == {"identity": True, "nullId": False, "withoutId": False}
        and zod["guest"]
        and zod["invalidId"]
    )
    yield rule(
        "OCA-005",
        "Nulabilidade da identidade",
        "identity",
        "pass" if aligned else "confirmed",
        [
            location("schemas/identity/auth.py", "id: UUID"),
            source_line(API + "contracts/identity.ts", "id: z.uuid"),
        ],
        "backend/tests/contracts/openapi.json#/components/schemas/Identity",
        "A sessão anônima admite null. Uma identidade autenticada exige UUID no servidor e no cliente.",
        "Pydantic e Zod aceitaram apenas o UUID válido."
        if aligned
        else "Há divergência na validação de identidades.",
        "Uma resposta permitida pelo schema pode falhar no cliente. A sessão usual tem UUID.",
        "Definir se toda identidade autenticada deve emitir um UUID antes de alinhar os dois schemas.",
        severity="medium",
    )
    parser, submit = client["parser"], client["coordinator"]
    ambiguous = (
        any(
            parser[key]["completed"] or submit[key]["accepted"]
            for key in ("noReady", "doubleReady", "doubleTerminal")
        )
        or parser["doubleReady"]["starts"] > 1
    )
    yield rule(
        "OCA-006",
        "Ordem de eventos da conversa",
        "streaming",
        "review" if ambiguous else "pass",
        [
            source_line(API + "stream.ts", "export async function consume"),
            source_line(CHAT + "submitTurn.ts", "const accept ="),
        ],
        "backend/app/services/ai/stream.py",
        "Uma abertura antes da conclusão e no máximo uma mensagem final.",
        f"Conclusão isolada aceita pelo leitor? {'Sim' if parser['noReady']['completed'] else 'Não'}. "
        f"Em abertura dupla, o leitor chamou {parser['doubleReady']['starts']} vezes e "
        f"o coordenador aceitou {submit['doubleReady']['accepts']} vez.",
        "O uso isolado do leitor pode contornar verificações presentes no coordenador.",
        "Definir a responsabilidade pela sequência e a política para eventos desconhecidos.",
        severity="medium",
    )
    model = provider["catalog"]["auto"]
    prices = {"gpt-6.3-astra": (4_800_000, 3_326_000), "gpt-6.2-sol": (1_200_000, 831_500)}
    comparable = all(
        prices.get(row["id"]) == (row["long"], row["cached_long"])
        for row in provider["catalog"].values()
    )
    yield rule(
        "OCA-007",
        "Estimativa fora do contexto curto",
        "cost",
        "pass" if comparable else "review",
        [location("ai/catalog.py", "def estimate("), location("services/ai/runs.py", ".estimate(")],
        "https://developers.openai.com/api/docs/pricing",
        "Cenário de referência de 29/12/2026 para Astra Standard com 300 mil tokens de entrada "
        "sem cache nem saída — 4.800.000 microdólares na faixa longa.",
        f"O modo auto ({model['id']}) estimou {model['long']} microdólares no exemplo sintético.",
        "Uma faixa incorreta pode subestimar o custo de contextos longos.",
        "Revalidar a tabela, o modelo e a faixa antes de usar a estimativa para decisões de cobrança.",
        severity="medium",
    )
    mixed = client["mixed"]
    yield rule(
        "OCA-008",
        "Tamanho de anexos reutilizados",
        "attachments",
        "confirmed" if mixed["client"] or mixed["server"] else "pass",
        [
            source_line(CHAT + "composer/attachments.ts", "all.reduce"),
            location("services/ai/runs.py", "max_upload_mb"),
        ],
        "backend/app/services/ai/runs.py",
        f"Respeitar {data['max_mib']} MiB ao combinar arquivos novos e reutilizados.",
        f"30 MiB novos e 40 MiB reutilizados. Interface {'aceitou' if mixed['client'] else 'recusou'}. "
        f"Servidor {'aceitou' if mixed['server'] else 'recusou'}.",
        "O usuário pode enviar arquivos novos antes de descobrir o excesso.",
        "Expor tamanhos confiáveis na seleção ou sinalizar a validação posterior. Preservar a validação do servidor.",
        severity="medium",
    )
    animated = provider["animated"]["sent"]
    yield rule(
        "OCA-009",
        "Triagem de GIF animado",
        "images",
        "review" if animated or not provider["animated"].get("blocked") else "pass",
        [
            location("domain/files.py", "def validate_header"),
            location("services/storage/transfers.py", "mime = validate_header"),
        ],
        "https://developers.openai.com/api/docs/guides/images-vision",
        "O guia revisado em 29/12/2026 prevê GIF estático como entrada visual.",
        "O GIF sintético de dois quadros "
        + ("chegou" if animated else "não chegou")
        + " ao envio simulado.",
        "O provedor pode recusar o arquivo ao usá-lo como entrada visual.",
        "Rever a triagem específica de entrada visual sem restringir o armazenamento local.",
        severity="medium",
    )
