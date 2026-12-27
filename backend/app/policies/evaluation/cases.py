from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class PolicyEvalCase:
    case_id: str
    kind: str
    text: str
    expected: tuple[tuple[str, Any], ...]
    context: str = ""
    attachment_hints: tuple[dict[str, Any], ...] = ()
    previous_container_id: str = ""


def expected_fields(**values: Any) -> tuple[tuple[str, Any], ...]:
    return tuple(values.items())


EVAL_CASES: tuple[PolicyEvalCase, ...] = (
    # Web search: live/current/high-stakes information.
    PolicyEvalCase(
        "web_current_001",
        "web",
        "noticias recentes sobre regulacao de IA",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_current_002",
        "web",
        "latest OpenAI API release notes",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_current_003",
        "web",
        "weather forecast tomorrow in Rio",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_current_004",
        "web",
        "clima amanha em Curitiba",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_current_005",
        "web",
        "eventos hoje em Sao Paulo",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_current_006",
        "web",
        "concert tickets this weekend in Berlin",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_current_007",
        "web",
        "placar do jogo agora",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_current_008",
        "web",
        "score right now Palmeiras",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_current_009",
        "web",
        "flight status AA100 today",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_current_010",
        "web",
        "status do voo hoje em Guarulhos",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_current_011",
        "web",
        "essa farmacia esta aberta agora",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_current_012",
        "web",
        "opening hours for this museum today",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_current_013",
        "web",
        "preco atual do iPhone",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_current_014",
        "web",
        "current USD BRL exchange rate",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_current_015",
        "web",
        "produto em estoque agora",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_current_016",
        "web",
        "hotel availability tonight",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_current_017",
        "web",
        "onde assistir esse filme hoje",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_current_018",
        "web",
        "new video from this creator today",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_current_019",
        "web",
        "latest software releases this week",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_current_020",
        "web",
        "vagas remotas python abertas hoje",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_current_021",
        "web",
        "nova lei tributaria entrou em vigor",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_current_022",
        "web",
        "latest medical guideline for hypertension",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_current_023",
        "web",
        "election polls today",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_current_024",
        "web",
        "resultado eleitoral atualizado",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_current_025",
        "web",
        "travel advisory now for Japan",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_current_026",
        "web",
        "\u6700\u65b0 OpenAI API \u6587\u6863",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_current_027",
        "web",
        "\ub274\uc2a4 AI \uaddc\uc81c \ud604\uc7ac",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_current_028",
        "web",
        "cite sources for current pricing",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_current_029",
        "web",
        "pesquise a fundo com varias fontes",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_current_030",
        "web",
        "docs atuais em example.com",
        expected_fields(search_context_size="high", allowed_domains=["example.com"]),
    ),
    # Web search: medium research where some web context helps.
    PolicyEvalCase(
        "web_research_001",
        "web",
        "compare modern CRM tools",
        expected_fields(search_context_size="medium"),
    ),
    PolicyEvalCase(
        "web_research_002",
        "web",
        "recommend a library for PDF extraction",
        expected_fields(search_context_size="medium"),
    ),
    PolicyEvalCase(
        "web_research_003",
        "web",
        "bibliografia para trabalho escolar",
        expected_fields(search_context_size="medium"),
    ),
    PolicyEvalCase(
        "web_research_004",
        "web",
        "videos educativos sobre calculo",
        expected_fields(search_context_size="medium"),
    ),
    PolicyEvalCase(
        "web_research_005",
        "web",
        "artigos academicos sobre historia recente",
        expected_fields(search_context_size="medium"),
    ),
    PolicyEvalCase(
        "web_research_006",
        "web",
        "overview of available tools for transcription",
        expected_fields(search_context_size="medium"),
    ),
    # Web search: stable/local knowledge should stay light.
    PolicyEvalCase(
        "web_stable_001", "web", "o que e DNS", expected_fields(search_context_size="low")
    ),
    PolicyEvalCase(
        "web_stable_002", "web", "what is recursion", expected_fields(search_context_size="low")
    ),
    PolicyEvalCase(
        "web_stable_003",
        "web",
        "historia de Roma antiga",
        expected_fields(search_context_size="low"),
    ),
    PolicyEvalCase(
        "web_stable_004", "web", "quem foi Alan Turing", expected_fields(search_context_size="low")
    ),
    PolicyEvalCase(
        "web_stable_005",
        "web",
        "escreva um poema original",
        expected_fields(search_context_size="low"),
    ),
    PolicyEvalCase(
        "web_stable_006", "web", "resuma este texto", expected_fields(search_context_size="low")
    ),
    PolicyEvalCase(
        "web_stable_007", "web", "explique fotossintese", expected_fields(search_context_size="low")
    ),
    PolicyEvalCase(
        "web_stable_008",
        "web",
        "roteiro ficticio para video",
        expected_fields(search_context_size="low"),
    ),
    PolicyEvalCase(
        "web_stable_009",
        "web",
        "ideias para uma historia original",
        expected_fields(search_context_size="low"),
    ),
    PolicyEvalCase(
        "web_stable_010",
        "web",
        "translate this sentence to English",
        expected_fields(search_context_size="low"),
    ),
    # Code interpreter: medium workloads.
    PolicyEvalCase(
        "ci_medium_001",
        "ci",
        "analyze this csv and make a chart",
        expected_fields(memory_limit="4g"),
    ),
    PolicyEvalCase(
        "ci_medium_002",
        "ci",
        "analise este xlsx e gere um grafico",
        expected_fields(memory_limit="4g"),
    ),
    PolicyEvalCase(
        "ci_medium_003", "ci", "debug this python code", expected_fields(memory_limit="4g")
    ),
    PolicyEvalCase(
        "ci_medium_004",
        "ci",
        "calculate statistics from this table",
        expected_fields(memory_limit="4g"),
    ),
    PolicyEvalCase(
        "ci_medium_005", "ci", "extract data from this pdf", expected_fields(memory_limit="4g")
    ),
    PolicyEvalCase(
        "ci_medium_006", "ci", "transform this json into csv", expected_fields(memory_limit="4g")
    ),
    PolicyEvalCase(
        "ci_medium_007",
        "ci",
        "plot a graph from the uploaded file",
        expected_fields(memory_limit="4g"),
    ),
    PolicyEvalCase(
        "ci_medium_008",
        "ci",
        "analise o arquivo anexado",
        expected_fields(memory_limit="4g"),
        attachment_hints=(
            {"file_id": "file_eval", "filename": "dados.csv", "extension": ".csv", "bytes": 12000},
        ),
    ),
    # Code interpreter: heavy and very heavy workloads.
    PolicyEvalCase(
        "ci_heavy_001", "ci", "process multiple large files", expected_fields(memory_limit="16g")
    ),
    PolicyEvalCase(
        "ci_heavy_002",
        "ci",
        "large dataset with millions of rows",
        expected_fields(memory_limit="16g"),
    ),
    PolicyEvalCase(
        "ci_heavy_003", "ci", "dataset grande em parquet", expected_fields(memory_limit="16g")
    ),
    PolicyEvalCase(
        "ci_heavy_004", "ci", "aggregate several parquet files", expected_fields(memory_limit="16g")
    ),
    PolicyEvalCase(
        "ci_heavy_005",
        "ci",
        "analise este parquet",
        expected_fields(memory_limit="16g"),
        attachment_hints=(
            {
                "file_id": "file_eval",
                "filename": "base.parquet",
                "extension": ".parquet",
                "bytes": 900000000,
            },
        ),
    ),
    PolicyEvalCase(
        "ci_heavy_006",
        "ci",
        "treinar modelo com muitos registros",
        expected_fields(memory_limit="16g"),
    ),
    PolicyEvalCase(
        "ci_very_heavy_001", "ci", "terabytes of data", expected_fields(memory_limit="64g")
    ),
    PolicyEvalCase(
        "ci_very_heavy_002",
        "ci",
        "muito pesado precisa de 64g",
        expected_fields(memory_limit="64g"),
    ),
    PolicyEvalCase(
        "ci_very_heavy_003",
        "ci",
        "processar arquivo gigante",
        expected_fields(memory_limit="64g"),
        attachment_hints=(
            {
                "file_id": "file_eval",
                "filename": "huge.csv",
                "extension": ".csv",
                "bytes": 4 * 1024**3,
            },
        ),
    ),
    # Code interpreter: continuation/reset/no intent.
    PolicyEvalCase(
        "ci_continue_001",
        "ci",
        "continue from the previous result",
        expected_fields(reuse_container=True, container_mode="explicit"),
        previous_container_id="cntr_eval",
    ),
    PolicyEvalCase(
        "ci_continue_002",
        "ci",
        "continua de onde parou",
        expected_fields(reuse_container=True, container_mode="explicit"),
        previous_container_id="cntr_eval",
    ),
    PolicyEvalCase(
        "ci_continue_003",
        "ci",
        "use the same file as before",
        expected_fields(reuse_container=True, container_mode="explicit"),
        previous_container_id="cntr_eval",
    ),
    PolicyEvalCase(
        "ci_continue_004",
        "ci",
        "segue com o mesmo arquivo",
        expected_fields(reuse_container=True, container_mode="explicit"),
        previous_container_id="cntr_eval",
    ),
    PolicyEvalCase(
        "ci_reset_001",
        "ci",
        "nova analise com outro arquivo",
        expected_fields(reuse_container=False, container_mode="auto"),
        previous_container_id="cntr_eval",
    ),
    PolicyEvalCase(
        "ci_reset_002",
        "ci",
        "ignore previous dataset",
        expected_fields(reuse_container=False, container_mode="auto"),
        previous_container_id="cntr_eval",
    ),
    PolicyEvalCase(
        "ci_none_001",
        "ci",
        "write an email",
        expected_fields(memory_limit="1g", reuse_container=False),
    ),
    PolicyEvalCase(
        "ci_none_002",
        "ci",
        "historia do brasil",
        expected_fields(memory_limit="1g", reuse_container=False),
    ),
)


ADDITIONAL_EVAL_CASES: tuple[PolicyEvalCase, ...] = (
    # More user profiles: students, teachers, legal, finance, health, travel, media, operators.
    PolicyEvalCase(
        "web_profile_high_001",
        "web",
        "student needs recent sources about climate policy",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_profile_high_002",
        "web",
        "professor asked for updated citations about ai law",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_profile_high_003",
        "web",
        "journalist checking latest official statement",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_profile_high_004",
        "web",
        "developer needs latest sdk migration guide",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_profile_high_005",
        "web",
        "current npm package security advisory",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_profile_high_006",
        "web",
        "lawyer needs regulation that changed this year",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_profile_high_007",
        "web",
        "new tax rule effective now",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_profile_high_008",
        "web",
        "investor checking stock price right now",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_profile_high_009",
        "web",
        "doctor checking latest treatme ent guideline",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_profile_high_010",
        "web",
        "medicine recall notice today",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_profile_high_011",
        "web",
        "parent checking school closure today",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_profile_high_012",
        "web",
        "restaurant open now near me",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_profile_high_013",
        "web",
        "same day delivery availability",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_profile_high_014",
        "web",
        "air quality index today",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_profile_high_015",
        "web",
        "who won the game today",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_profile_high_016",
        "web",
        "movie showtimes today",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_profile_high_017",
        "web",
        "game patch notes released today",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_profile_high_018",
        "web",
        "buscar noticias actuales sobre economia",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_profile_high_019",
        "web",
        "meteo demain dans ma ville",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_profile_high_020",
        "web",
        "aktuelle preise und verfugbarkeit",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_profile_high_021",
        "web",
        "docs atuais em docs.python.org",
        expected_fields(search_context_size="high", allowed_domains=["docs.python.org"]),
    ),
    PolicyEvalCase(
        "web_profile_high_022",
        "web",
        "current api rate limits documentation",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_profile_high_023",
        "web",
        "ticket availability for tonight",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_profile_high_024",
        "web",
        "travel health advisory now",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_profile_medium_001",
        "web",
        "student wants bibliography about renewable energy",
        expected_fields(search_context_size="medium"),
    ),
    PolicyEvalCase(
        "web_profile_medium_002",
        "web",
        "teacher needs examples of classroom activities",
        expected_fields(search_context_size="medium"),
    ),
    PolicyEvalCase(
        "web_profile_medium_003",
        "web",
        "compare project management methodologies",
        expected_fields(search_context_size="medium"),
    ),
    PolicyEvalCase(
        "web_profile_medium_004",
        "web",
        "overview of crm options for a small business",
        expected_fields(search_context_size="medium"),
    ),
    PolicyEvalCase(
        "web_profile_medium_005",
        "web",
        "find examples of successful landing pages",
        expected_fields(search_context_size="medium"),
    ),
    PolicyEvalCase(
        "web_profile_medium_006",
        "web",
        "compare transcription services",
        expected_fields(search_context_size="medium"),
    ),
    PolicyEvalCase(
        "web_profile_medium_007",
        "web",
        "references for a school debate",
        expected_fields(search_context_size="medium"),
    ),
    PolicyEvalCase(
        "web_profile_medium_008",
        "web",
        "market overview for coffee shops",
        expected_fields(search_context_size="medium"),
    ),
    PolicyEvalCase(
        "web_profile_medium_009",
        "web",
        "computer science resources for beginners",
        expected_fields(search_context_size="medium"),
    ),
    PolicyEvalCase(
        "web_profile_medium_010",
        "web",
        "fuentes para una tarea universitaria",
        expected_fields(search_context_size="medium"),
    ),
    PolicyEvalCase(
        "web_profile_medium_011",
        "web",
        "recherche bibliographique pour un devoir",
        expected_fields(search_context_size="medium"),
    ),
    PolicyEvalCase(
        "web_profile_medium_012",
        "web",
        "vergleich von projektmanagement tools",
        expected_fields(search_context_size="medium"),
    ),
    PolicyEvalCase(
        "web_profile_low_001",
        "web",
        "write a friendly email to my client",
        expected_fields(search_context_size="low"),
    ),
    PolicyEvalCase(
        "web_profile_low_002",
        "web",
        "create a fictional story outline",
        expected_fields(search_context_size="low"),
    ),
    PolicyEvalCase(
        "web_profile_low_003",
        "web",
        "summarize the text I pasted",
        expected_fields(search_context_size="low"),
    ),
    PolicyEvalCase(
        "web_profile_low_004",
        "web",
        "translate this sentence into spanish",
        expected_fields(search_context_size="low"),
    ),
    PolicyEvalCase(
        "web_profile_low_005",
        "web",
        "explain algebra like I am twelve",
        expected_fields(search_context_size="low"),
    ),
    PolicyEvalCase(
        "web_profile_low_006",
        "web",
        "make a study plan",
        expected_fields(search_context_size="low"),
    ),
    PolicyEvalCase(
        "web_profile_low_007",
        "web",
        "generate interview questions",
        expected_fields(search_context_size="low"),
    ),
    PolicyEvalCase(
        "web_profile_low_008",
        "web",
        "explain basic html",
        expected_fields(search_context_size="low"),
    ),
    PolicyEvalCase(
        "web_profile_low_009",
        "web",
        "resuma o texto abaixo",
        expected_fields(search_context_size="low"),
    ),
    PolicyEvalCase(
        "web_profile_low_010",
        "web",
        "escribe un poema original",
        expected_fields(search_context_size="low"),
    ),
    PolicyEvalCase(
        "web_profile_low_011",
        "web",
        "erklaere was dns ist",
        expected_fields(search_context_size="low"),
    ),
    PolicyEvalCase(
        "web_profile_low_012",
        "web",
        "spiega la ricorsione",
        expected_fields(search_context_size="low"),
    ),
    # More Code Interpreter profiles: analysts, office users, developers, data engineers.
    PolicyEvalCase(
        "ci_profile_medium_001",
        "ci",
        "clean this csv and show missing values",
        expected_fields(memory_limit="4g"),
    ),
    PolicyEvalCase(
        "ci_profile_medium_002",
        "ci",
        "merge two spreadsheets and deduplicate rows",
        expected_fields(memory_limit="4g"),
    ),
    PolicyEvalCase(
        "ci_profile_medium_003",
        "ci",
        "make a pivot table from this xlsx",
        expected_fields(memory_limit="4g"),
    ),
    PolicyEvalCase(
        "ci_profile_medium_004",
        "ci",
        "inspect this json and summarize fields",
        expected_fields(memory_limit="4g"),
    ),
    PolicyEvalCase(
        "ci_profile_medium_005",
        "ci",
        "ocr this image and return a table",
        expected_fields(memory_limit="4g"),
    ),
    PolicyEvalCase(
        "ci_profile_medium_006",
        "ci",
        "run unit tests for this small snippet",
        expected_fields(memory_limit="4g"),
    ),
    PolicyEvalCase(
        "ci_profile_medium_007",
        "ci",
        "parse server logs and count errors",
        expected_fields(memory_limit="4g"),
    ),
    PolicyEvalCase(
        "ci_profile_medium_008",
        "ci",
        "analise esta planilha de vendas",
        expected_fields(memory_limit="4g"),
    ),
    PolicyEvalCase(
        "ci_profile_medium_009",
        "ci",
        "procesa esta hoja de calculo",
        expected_fields(memory_limit="4g"),
    ),
    PolicyEvalCase(
        "ci_profile_medium_010",
        "ci",
        "analysiere diese tabelle",
        expected_fields(memory_limit="4g"),
    ),
    PolicyEvalCase(
        "ci_profile_medium_011",
        "ci",
        "analyze uploaded invoice pdf",
        expected_fields(memory_limit="4g"),
        attachment_hints=(
            {
                "file_id": "file_eval",
                "filename": "invoice.pdf",
                "extension": ".pdf",
                "bytes": 500000,
            },
        ),
    ),
    PolicyEvalCase(
        "ci_profile_medium_012",
        "ci",
        "transform excel rows into json",
        expected_fields(memory_limit="4g"),
        attachment_hints=(
            {
                "file_id": "file_eval",
                "filename": "orders.xlsx",
                "extension": ".xlsx",
                "bytes": 1000000,
            },
        ),
    ),
    PolicyEvalCase(
        "ci_profile_heavy_001",
        "ci",
        "process ten large parquet files",
        expected_fields(memory_limit="16g"),
    ),
    PolicyEvalCase(
        "ci_profile_heavy_002",
        "ci",
        "aggregate millions of sales rows",
        expected_fields(memory_limit="16g"),
    ),
    PolicyEvalCase(
        "ci_profile_heavy_003",
        "ci",
        "join a large sqlite database with csv exports",
        expected_fields(memory_limit="16g"),
    ),
    PolicyEvalCase(
        "ci_profile_heavy_004",
        "ci",
        "deduplicate a million contact records",
        expected_fields(memory_limit="16g"),
    ),
    PolicyEvalCase(
        "ci_profile_heavy_005",
        "ci",
        "dataset grande com milhoes de linhas",
        expected_fields(memory_limit="16g"),
    ),
    PolicyEvalCase(
        "ci_profile_heavy_006",
        "ci",
        "profile a big dataset with many columns",
        expected_fields(memory_limit="16g"),
        attachment_hints=(
            {
                "file_id": "file_eval",
                "filename": "warehouse.db",
                "extension": ".db",
                "bytes": 800000000,
            },
        ),
    ),
    PolicyEvalCase(
        "ci_profile_very_heavy_001",
        "ci",
        "process a dataset larger than 10gb",
        expected_fields(memory_limit="64g"),
    ),
    PolicyEvalCase(
        "ci_profile_very_heavy_002",
        "ci",
        "needs maximum memory for huge parquet files",
        expected_fields(memory_limit="64g"),
    ),
    PolicyEvalCase(
        "ci_profile_very_heavy_003",
        "ci",
        "arquivo enorme acima de 10gb",
        expected_fields(memory_limit="64g"),
    ),
    PolicyEvalCase(
        "ci_profile_continue_001",
        "ci",
        "use the dataframe already loaded",
        expected_fields(reuse_container=True, container_mode="explicit"),
        previous_container_id="cntr_eval",
    ),
    PolicyEvalCase(
        "ci_profile_continue_002",
        "ci",
        "export the table you just created",
        expected_fields(reuse_container=True, container_mode="explicit"),
        previous_container_id="cntr_eval",
    ),
    PolicyEvalCase(
        "ci_profile_continue_003",
        "ci",
        "continua usando o dataframe anterior",
        expected_fields(reuse_container=True, container_mode="explicit"),
        previous_container_id="cntr_eval",
    ),
    PolicyEvalCase(
        "ci_profile_continue_004",
        "ci",
        "sigue con el mismo archivo",
        expected_fields(reuse_container=True, container_mode="explicit"),
        previous_container_id="cntr_eval",
    ),
    PolicyEvalCase(
        "ci_profile_reset_001",
        "ci",
        "start over with a fresh container",
        expected_fields(reuse_container=False, container_mode="auto"),
        previous_container_id="cntr_eval",
    ),
    PolicyEvalCase(
        "ci_profile_reset_002",
        "ci",
        "discard the previous python state",
        expected_fields(reuse_container=False, container_mode="auto"),
        previous_container_id="cntr_eval",
    ),
    PolicyEvalCase(
        "ci_profile_reset_003",
        "ci",
        "nao use o arquivo anterior",
        expected_fields(reuse_container=False, container_mode="auto"),
        previous_container_id="cntr_eval",
    ),
    PolicyEvalCase(
        "ci_profile_none_001",
        "ci",
        "explain what a csv file is",
        expected_fields(memory_limit="1g", reuse_container=False),
    ),
    PolicyEvalCase(
        "ci_profile_none_002",
        "ci",
        "write sql examples but do not run them",
        expected_fields(memory_limit="1g", reuse_container=False),
    ),
    PolicyEvalCase(
        "ci_profile_none_003",
        "ci",
        "teach me statistics basics",
        expected_fields(memory_limit="1g", reuse_container=False),
    ),
    PolicyEvalCase(
        "ci_profile_none_004",
        "ci",
        "review this code by reading only",
        expected_fields(memory_limit="1g", reuse_container=False),
    ),
    PolicyEvalCase(
        "ci_profile_none_005",
        "ci",
        "ideias para painel de vendas",
        expected_fields(memory_limit="1g", reuse_container=False),
    ),
    PolicyEvalCase(
        "ci_profile_none_006",
        "ci",
        "history of spreadsheets",
        expected_fields(memory_limit="1g", reuse_container=False),
    ),
)


IRONIC_EVAL_CASES: tuple[PolicyEvalCase, ...] = (
    PolicyEvalCase(
        "web_irony_high_001",
        "web",
        "sure, because prices from last year are always right, check the current price",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_irony_high_002",
        "web",
        "yeah totally, old docs never change, get the latest docs",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_irony_high_003",
        "web",
        "obviously the weather from yesterday helps me tomorrow, check the forecast",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_irony_high_004",
        "web",
        "claro, vou confiar no preco antigo, ve o preco atual",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_irony_high_005",
        "web",
        "beleza, vou adivinhar o placar, ve o resultado agora",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_irony_high_006",
        "web",
        "si claro, los precios viejos siempre sirven, busca el precio actual",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_irony_high_007",
        "web",
        "klar, alte dokumentation ist immer aktuell, pruefe die aktuelle version",
        expected_fields(search_context_size="high"),
    ),
    PolicyEvalCase(
        "web_irony_medium_001",
        "web",
        "sure, because choosing tools without comparing them is genius",
        expected_fields(search_context_size="medium"),
    ),
    PolicyEvalCase(
        "web_irony_medium_002",
        "web",
        "claro, vou escolher qualquer ferramenta, compara as opcoes",
        expected_fields(search_context_size="medium"),
    ),
    PolicyEvalCase(
        "web_irony_medium_003",
        "web",
        "bien sur, aucune bibliographie necessaire, trouve des references",
        expected_fields(search_context_size="medium"),
    ),
    PolicyEvalCase(
        "web_irony_low_001",
        "web",
        "sure, because I definitely need the internet to write a poem",
        expected_fields(search_context_size="low"),
    ),
    PolicyEvalCase(
        "web_irony_low_002",
        "web",
        "yeah, call nasa so we can translate this sentence",
        expected_fields(search_context_size="low"),
    ),
    PolicyEvalCase(
        "web_irony_low_003",
        "web",
        "claro, precisa da nasa pra escrever um email",
        expected_fields(search_context_size="low"),
    ),
    PolicyEvalCase(
        "web_irony_low_004",
        "web",
        "obvio, precisa de noticia atual pra explicar dns",
        expected_fields(search_context_size="low"),
    ),
    PolicyEvalCase(
        "ci_irony_medium_001",
        "ci",
        "sure, because manually cleaning this csv sounds fun",
        expected_fields(memory_limit="4g"),
    ),
    PolicyEvalCase(
        "ci_irony_medium_002",
        "ci",
        "yeah, I love drawing charts by hand, analyze this spreadsheet",
        expected_fields(memory_limit="4g"),
    ),
    PolicyEvalCase(
        "ci_irony_medium_003",
        "ci",
        "claro, adoro limpar csv na mao, analise este arquivo",
        expected_fields(memory_limit="4g"),
    ),
    PolicyEvalCase(
        "ci_irony_medium_004",
        "ci",
        "maravilha, vou depurar python mentalmente, rode o codigo",
        expected_fields(memory_limit="4g"),
    ),
    PolicyEvalCase(
        "ci_irony_heavy_001",
        "ci",
        "sure, a million rows in excel will be relaxing, process the dataset",
        expected_fields(memory_limit="16g"),
    ),
    PolicyEvalCase(
        "ci_irony_heavy_002",
        "ci",
        "claro, milhoes de linhas no olho e tranquilo, processa os dados",
        expected_fields(memory_limit="16g"),
    ),
    PolicyEvalCase(
        "ci_irony_very_heavy_001",
        "ci",
        "sure, ten gigabytes should fit in a calculator, use maximum memory",
        expected_fields(memory_limit="64g"),
    ),
    PolicyEvalCase(
        "ci_irony_very_heavy_002",
        "ci",
        "sim, terabytes sao pequenininhos, usa 64g",
        expected_fields(memory_limit="64g"),
    ),
    PolicyEvalCase(
        "ci_irony_continue_001",
        "ci",
        "claro, descarta tudo que acabou de calcular, brincadeira, continua",
        expected_fields(reuse_container=True, container_mode="explicit"),
        previous_container_id="cntr_eval",
    ),
    PolicyEvalCase(
        "ci_irony_continue_002",
        "ci",
        "yeah, forget the dataframe you already made, use the previous one",
        expected_fields(reuse_container=True, container_mode="explicit"),
        previous_container_id="cntr_eval",
    ),
    PolicyEvalCase(
        "ci_irony_reset_001",
        "ci",
        "yeah, mix this new dataset with the previous one, just kidding reset it",
        expected_fields(reuse_container=False, container_mode="auto"),
        previous_container_id="cntr_eval",
    ),
    PolicyEvalCase(
        "ci_irony_reset_002",
        "ci",
        "claro, mistura tudo com o arquivo antigo, so que nao, comece do zero",
        expected_fields(reuse_container=False, container_mode="auto"),
        previous_container_id="cntr_eval",
    ),
    PolicyEvalCase(
        "ci_irony_none_001",
        "ci",
        "sure, run a supercomputer to explain what a csv is",
        expected_fields(memory_limit="1g", reuse_container=False),
    ),
    PolicyEvalCase(
        "ci_irony_none_002",
        "ci",
        "sim, usa code interpreter pra escrever um email",
        expected_fields(memory_limit="1g", reuse_container=False),
    ),
)


EVAL_CASES = EVAL_CASES + ADDITIONAL_EVAL_CASES + IRONIC_EVAL_CASES


__all__ = [
    "ADDITIONAL_EVAL_CASES",
    "EVAL_CASES",
    "IRONIC_EVAL_CASES",
    "PolicyEvalCase",
    "expected_fields",
]
