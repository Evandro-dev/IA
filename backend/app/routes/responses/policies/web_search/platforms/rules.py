from __future__ import annotations

from ...shared.types import TextProfile

PLATFORM_DOMAIN_RULES = (
    (("youtube", "youtu.be"), ("youtube.com",)),
    (("spotify",), ("spotify.com",)),
    (("soundcloud",), ("soundcloud.com",)),
    (("github", "git hub"), ("github.com",)),
    (("npm",), ("npmjs.com",)),
    (("pypi",), ("pypi.org",)),
    (("stackoverflow", "stack overflow"), ("stackoverflow.com",)),
    (("reddit",), ("reddit.com",)),
    (("wikipedia",), ("wikipedia.org",)),
    (("pubmed",), ("pubmed.ncbi.nlm.nih.gov",)),
    (("google scholar",), ("scholar.google.com",)),
)

PLATFORM_SEARCH_INTENT_TERMS = (
    "ache",
    "assistir",
    "buscar",
    "busca",
    "find",
    "link",
    "listen",
    "look up",
    "musica",
    "music",
    "onde",
    "ouvir",
    "pesquise",
    "procure",
    "procurar",
    "search",
    "song",
    "video",
    "watch",
    "where",
)


def extract_platform_domains(profile: TextProfile) -> list[str]:
    text = f"{profile.current.lower()} {profile.current_folded}"
    has_search_intent = any(term in text for term in PLATFORM_SEARCH_INTENT_TERMS)
    if not has_search_intent:
        return []

    domains: list[str] = []
    seen = set()
    for terms, rule_domains in PLATFORM_DOMAIN_RULES:
        if not any(term in text for term in terms):
            continue
        for domain in rule_domains:
            if domain in seen:
                continue
            seen.add(domain)
            domains.append(domain)
            if len(domains) >= 4:
                return domains
    return domains


__all__ = [
    "PLATFORM_DOMAIN_RULES",
    "PLATFORM_SEARCH_INTENT_TERMS",
    "extract_platform_domains",
]
