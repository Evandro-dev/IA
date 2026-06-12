from __future__ import annotations

from ...shared.semantic import PrototypeIntent

WEB_PROTOTYPES = (
    PrototypeIntent(
        name="freshness_check",
        weight=4.0,
        examples=(
            "check whether this is still true",
            "verify if this information is still accurate",
            "confere se isso ainda procede",
            "isso continua valendo",
            "is this still up to date",
            "is this still current",
            "has anything changed",
            "anything changed this week",
            "sigue siendo valido",
        ),
        threshold=0.24,
    ),
    PrototypeIntent(
        name="official_reference",
        weight=1.8,
        examples=(
            "look up the official documentation",
            "check the vendor docs",
            "consult the api reference",
            "confira na documentacao oficial",
            "preciso da referencia oficial",
            "manual oficial da biblioteca",
            "official sdk reference",
        ),
        threshold=0.25,
    ),
    PrototypeIntent(
        name="evidence_request",
        weight=1.8,
        examples=(
            "answer with citations",
            "include sources for every claim",
            "show where this came from",
            "traga fontes confiaveis",
            "comprove com referencias",
            "baseado em fontes",
            "con fuentes",
        ),
        threshold=0.25,
    ),
    PrototypeIntent(
        name="market_or_legal_change",
        weight=1.8,
        examples=(
            "current price and availability",
            "terms changed recently",
            "new regulation or legal requirement",
            "mudanca de preco ou disponibilidade",
            "nova regra entrou em vigor",
            "cambio de precio o regulacion",
        ),
        threshold=0.24,
    ),
    PrototypeIntent(
        name="selection_research",
        weight=1.3,
        examples=(
            "which option should i choose",
            "compare the best choices",
            "rank these alternatives",
            "qual deles vale mais a pena",
            "comparar alternativas",
            "recommend the best current option",
        ),
        threshold=0.25,
    ),
    PrototypeIntent(
        name="weather_or_events",
        weight=2.4,
        examples=(
            "will it rain tomorrow",
            "weather forecast for my city",
            "what events are happening this weekend",
            "quais eventos acontecem hoje",
            "previsao do tempo para amanha",
            "agenda de shows perto de mim",
        ),
        threshold=0.24,
    ),
    PrototypeIntent(
        name="media_lookup",
        weight=1.5,
        examples=(
            "where can i watch this movie",
            "latest music releases",
            "new video from this creator",
            "onde assistir esse filme",
            "musicas lancadas hoje",
            "video novo no youtube",
        ),
        threshold=0.25,
    ),
    PrototypeIntent(
        name="live_status",
        weight=2.4,
        examples=(
            "what is the score right now",
            "is this place open now",
            "check flight status",
            "traffic conditions on this route",
            "esta aberto agora",
            "qual o placar do jogo",
            "status do voo",
            "como esta o transito",
        ),
        threshold=0.24,
    ),
    PrototypeIntent(
        name="health_or_safety",
        weight=2.0,
        examples=(
            "latest medical guideline",
            "drug dosage and side effects",
            "health advisory update",
            "orientacao medica atualizada",
            "efeitos colaterais do remedio",
            "alerta de seguranca",
        ),
        threshold=0.24,
    ),
)


__all__ = ["WEB_PROTOTYPES"]
