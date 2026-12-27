from __future__ import annotations

from ..shared.types import TermGroup

RECENCY_GROUP = TermGroup(
    name="recency",
    weight=2.2,
    terms=(
        "agora",
        "aktuell",
        "actual",
        "actuales",
        "actuel",
        "atual",
        "aktuelle",
        "aujourd'hui",
        "current",
        "heute",
        "hoje",
        "hoy",
        "latest",
        "mais recente",
        "newest",
        "now",
        "recente",
        "recientes",
        "recent",
        "dernier",
        "ultimo",
        "today",
        "\u6700\u65b0",
        "\u73b0\u5728",
        "\u4eca\u65e5",
        "\u6700\u8fd1",
        "\ud604\uc7ac",
    ),
)

SOURCE_GROUP = TermGroup(
    name="sources",
    weight=2.0,
    terms=(
        "citation",
        "citacao",
        "citations",
        "cite",
        "fontes",
        "fuentes",
        "references",
        "referencias",
        "source",
        "sources",
        "quelle",
        "quellen",
        "\u51fa\u5178",
        "\u5f15\u7528",
        "\u6765\u6e90",
    ),
)

DOCS_GROUP = TermGroup(
    name="technical_docs",
    weight=2.0,
    terms=(
        "api",
        "changelog",
        "developer docs",
        "docs",
        "documentacao",
        "documentacion",
        "documentation",
        "official",
        "oficial",
        "release notes",
        "sdk",
        "version",
        "versao",
        "\u5b98\u65b9",
        "\u6587\u6863",
        "\u30c9\u30ad\u30e5\u30e1\u30f3\u30c8",
    ),
)

NEWS_GROUP = TermGroup(
    name="news",
    weight=2.1,
    terms=(
        "breaking",
        "headline",
        "manchete",
        "news",
        "noticia",
        "noticias",
        "nouvelles",
        "press release",
        "\u901f\u5831",
        "\u65b0\u95fb",
        "\ub274\uc2a4",
    ),
)

RESEARCH_GROUP = TermGroup(
    name="deep_research",
    weight=2.4,
    terms=(
        "busca profunda",
        "deep dive",
        "deep research",
        "fontes diferentes",
        "investigue",
        "investigar",
        "links de pesquisa",
        "links de pesquisas",
        "muitas fontes",
        "multiple links",
        "multiple sources",
        "pesquisa profunda",
        "pesquisa em varios sites",
        "pesquise a fundo",
        "research thoroughly",
        "several links",
        "several sources",
        "varias fontes",
        "varios links",
        "varios sites",
        "multi-source",
    ),
)

SCHOOL_RESEARCH_GROUP = TermGroup(
    name="school_or_academic_research",
    weight=1.6,
    terms=(
        "academic paper",
        "artigo academico",
        "artigos academicos",
        "bibliografia",
        "bibliography",
        "referencial teorico",
        "school assignment",
        "trabalho academico",
        "trabalho escolar",
    ),
)

COMPARISON_GROUP = TermGroup(
    name="comparison",
    weight=1.5,
    terms=(
        "best",
        "comparacao",
        "comparacion",
        "comparar",
        "compare",
        "melhor",
        "ranking",
        "recommend",
        "recomendacao",
        "recomendacion",
        "review",
        "versus",
        "\u6bd4\u8f83",
        "\u304a\u3059\u3059\u3081",
    ),
)

CREATIVE_LOCAL_GROUP = TermGroup(
    name="creative_without_search",
    weight=-2.2,
    terms=(
        "criar roteiro",
        "escreva",
        "explicar dns",
        "explain dns",
        "ficticio",
        "fictional",
        "ideias para",
        "interview questions",
        "poem",
        "poema",
        "roteiro ficticio",
        "write a poem",
    ),
)

TRANSLATION_GROUP = TermGroup(
    name="translation_without_search",
    weight=-4.0,
    terms=(
        "para ingles",
        "to english",
        "traducao",
        "traduzir",
        "traduza",
        "translate",
    ),
)

LEGAL_FINANCE_GROUP = TermGroup(
    name="legal_finance",
    weight=2.0,
    terms=(
        "law",
        "lei",
        "legal",
        "legislacao",
        "norma",
        "price",
        "pricing",
        "preis",
        "preise",
        "preco",
        "precio",
        "regulation",
        "regulacao",
        "regulamento",
        "tax",
        "\u7a0e",
        "\u6cd5\u5f8b",
        "\u6cd5\u89c4",
    ),
)

LOCAL_GROUP = TermGroup(
    name="local_context",
    weight=1.2,
    terms=(
        "near me",
        "perto de mim",
        "minha cidade",
        "ma ville",
        "no brasil",
        "em sao paulo",
        "local",
        "\u9644\u8fd1",
    ),
)

WEATHER_GROUP = TermGroup(
    name="weather_or_forecast",
    weight=3.0,
    terms=(
        "clima",
        "chuva",
        "air quality",
        "demain",
        "forecast",
        "meteo",
        "meteorologia",
        "previsao do tempo",
        "temperature",
        "temperatura",
        "tempo agora",
        "weather",
    ),
)

EVENTS_GROUP = TermGroup(
    name="events_or_schedule",
    weight=2.4,
    terms=(
        "agenda",
        "calendario",
        "concert",
        "evento",
        "eventos",
        "festival",
        "ingresso",
        "ingressos",
        "schedule",
        "show",
        "shows",
        "ticket",
        "tickets",
    ),
)

MEDIA_GROUP = TermGroup(
    name="media_availability",
    weight=1.6,
    terms=(
        "episode",
        "filme",
        "lancamento",
        "release",
        "streaming",
        "trailer",
        "video",
        "videos",
        "youtube",
    ),
)

JOBS_GROUP = TermGroup(
    name="jobs_or_opportunities",
    weight=1.8,
    terms=(
        "emprego",
        "jobs",
        "oportunidade",
        "oportunidades",
        "salary",
        "salario",
        "trabalho remoto",
        "vaga",
        "vagas",
    ),
)

SPORTS_GROUP = TermGroup(
    name="sports_or_scores",
    weight=2.5,
    terms=(
        "classificacao",
        "game score",
        "jogo hoje",
        "match result",
        "partida",
        "placar",
        "score",
        "standings",
        "tabela do campeonato",
    ),
)

HEALTH_GROUP = TermGroup(
    name="health_or_safety",
    weight=2.2,
    terms=(
        "bula",
        "contraindicacao",
        "contraindicacion",
        "dose",
        "dosage",
        "efeitos colaterais",
        "guideline",
        "medical",
        "medicamento",
        "remedio",
        "saude",
        "sintomas",
        "symptoms",
        "tratamento",
    ),
)

TRAVEL_GROUP = TermGroup(
    name="travel_or_transport",
    weight=2.4,
    terms=(
        "atraso",
        "flight",
        "flight status",
        "hotel",
        "passagem",
        "trafego",
        "transito",
        "travel advisory",
        "viagem",
        "voo",
        "voos",
        "same day delivery",
    ),
)

POLITICS_GROUP = TermGroup(
    name="politics_or_elections",
    weight=2.1,
    terms=(
        "candidate",
        "candidato",
        "debate eleitoral",
        "election debate",
        "election",
        "eleicao",
        "eleicoes",
        "governo",
        "ministerio",
        "poll",
        "politica",
        "presidente",
        "resultado eleitoral",
    ),
)

AVAILABILITY_GROUP = TermGroup(
    name="availability_or_hours",
    weight=2.1,
    terms=(
        "aberta agora",
        "aberto agora",
        "available now",
        "availability",
        "closed today",
        "closure today",
        "delivery availability",
        "disponibilidade",
        "em estoque",
        "esta aberta",
        "esta aberto",
        "estoque",
        "horario",
        "horario de funcionamento",
        "opening hours",
        "reservas",
        "school closure",
        "stock",
        "verfugbarkeit",
    ),
)

WEB_TERM_GROUPS = (
    RECENCY_GROUP,
    SOURCE_GROUP,
    DOCS_GROUP,
    NEWS_GROUP,
    RESEARCH_GROUP,
    SCHOOL_RESEARCH_GROUP,
    COMPARISON_GROUP,
    CREATIVE_LOCAL_GROUP,
    TRANSLATION_GROUP,
    LEGAL_FINANCE_GROUP,
    LOCAL_GROUP,
    WEATHER_GROUP,
    EVENTS_GROUP,
    MEDIA_GROUP,
    JOBS_GROUP,
    SPORTS_GROUP,
    HEALTH_GROUP,
    TRAVEL_GROUP,
    POLITICS_GROUP,
    AVAILABILITY_GROUP,
)

FORCE_HIGH_SIGNAL_NAMES = {
    "availability_or_hours",
    "health_or_safety",
    "politics_or_elections",
    "sports_or_scores",
    "travel_or_transport",
    "weather_or_forecast",
}


__all__ = [
    "AVAILABILITY_GROUP",
    "COMPARISON_GROUP",
    "CREATIVE_LOCAL_GROUP",
    "DOCS_GROUP",
    "EVENTS_GROUP",
    "FORCE_HIGH_SIGNAL_NAMES",
    "HEALTH_GROUP",
    "JOBS_GROUP",
    "LEGAL_FINANCE_GROUP",
    "LOCAL_GROUP",
    "MEDIA_GROUP",
    "NEWS_GROUP",
    "POLITICS_GROUP",
    "RECENCY_GROUP",
    "RESEARCH_GROUP",
    "SCHOOL_RESEARCH_GROUP",
    "SOURCE_GROUP",
    "SPORTS_GROUP",
    "TRANSLATION_GROUP",
    "TRAVEL_GROUP",
    "WEATHER_GROUP",
    "WEB_TERM_GROUPS",
]
