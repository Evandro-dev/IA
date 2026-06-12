from __future__ import annotations

import re
import unicodedata
from typing import Any, Iterable, List, Optional, Sequence
from urllib.parse import urlparse

from ..types import PolicySignal, TermGroup, TextProfile


DOMAIN_PATTERN = re.compile(
    r"(?:https?://)?(?:www\.)?"
    r"([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
    r"(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)*"
    r"\.[a-z]{2,})"
    r"(?:[/:?#][^\s]*)?",
    re.IGNORECASE,
)
VERSION_PATTERN = re.compile(r"\bv?\d+(?:\.\d+){1,3}(?:[-+][a-z0-9.-]+)?\b", re.IGNORECASE)
YEAR_PATTERN = re.compile(r"\b20[2-9]\d\b")
CURRENCY_PATTERN = re.compile(
    r"[\u0024\u20ac\u00a3\u00a5]|(?:\b(?:usd|eur|brl|price|pricing|cost|preco|precio|custo|reais|dolar)\b)",
    re.IGNORECASE,
)

COMMON_DOMAIN_TLDS = {
    "ai",
    "app",
    "br",
    "co",
    "com",
    "dev",
    "edu",
    "gov",
    "io",
    "net",
    "org",
}


def normalize_text(value: Any) -> str:
    return " ".join(str(value or "").split()).strip()


def fold_text(value: Any) -> str:
    text = normalize_text(value).lower()
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")


def make_text_profile(user_text: Optional[str], context_text: Optional[str]) -> TextProfile:
    current = normalize_text(user_text)
    context = normalize_text(context_text)
    current_folded = fold_text(current)
    return TextProfile(
        current=current,
        context=context,
        current_folded=current_folded,
        context_folded=fold_text(context),
        current_words=tuple(current_folded.split()),
    )


def _term_matches(term: str, unicode_text: str, folded_text: str) -> bool:
    raw = normalize_text(term).lower()
    folded = fold_text(raw)
    if not raw:
        return False

    def has_match(needle: str, haystack: str) -> bool:
        if not needle:
            return False
        if re.fullmatch(r"[a-z0-9_+-]+", needle):
            return bool(re.search(rf"(?<![a-z0-9_]){re.escape(needle)}(?![a-z0-9_])", haystack))
        return needle in haystack

    return bool(has_match(raw, unicode_text) or has_match(folded, folded_text))


def _find_term_hits(group: TermGroup, unicode_text: str, folded_text: str) -> tuple[str, ...]:
    hits: List[str] = []
    for term in group.terms:
        if _term_matches(term, unicode_text, folded_text):
            hits.append(term)
        if len(hits) >= 4:
            break
    return tuple(dict.fromkeys(hits))


def collect_group_signals(profile: TextProfile, groups: Sequence[TermGroup]) -> List[PolicySignal]:
    signals: List[PolicySignal] = []
    current_lower = profile.current.lower()
    context_lower = profile.context.lower()

    for group in groups:
        current_hits = _find_term_hits(group, current_lower, profile.current_folded)
        context_hits = _find_term_hits(group, context_lower, profile.context_folded)
        if current_hits:
            signals.append(PolicySignal(group.name, group.weight, current_hits))
        elif context_hits:
            signals.append(
                PolicySignal(
                    f"{group.name}_context",
                    group.weight * group.context_weight,
                    context_hits,
                )
            )

    return signals


def _normalize_domain(value: Any) -> str:
    raw = str(value or "").strip().lower()
    if not raw:
        return ""
    parsed = urlparse(raw if "://" in raw else f"https://{raw}")
    host = (parsed.netloc or parsed.path.split("/")[0]).strip().lower().strip(".")
    if host.startswith("www."):
        host = host[4:]
    return host


def _looks_like_public_domain(host: str) -> bool:
    parts = str(host or "").strip().lower().split(".")
    return len(parts) >= 2 and parts[-1] in COMMON_DOMAIN_TLDS


def extract_public_domains(value: Optional[str]) -> List[str]:
    text = fold_text(value)
    seen = set()
    domains: List[str] = []
    for match in DOMAIN_PATTERN.finditer(text):
        host = _normalize_domain(match.group(1))
        if not host or host in seen or not _looks_like_public_domain(host):
            continue
        seen.add(host)
        domains.append(host)
        if len(domains) >= 4:
            break
    return domains


def score(signals: Iterable[PolicySignal]) -> float:
    return round(sum(signal.weight for signal in signals), 2)


def reason(signals: Sequence[PolicySignal], *, score_value: float) -> str:
    if not signals:
        return f"local policy score={score_value}"
    names = ", ".join(signal.name for signal in signals[:6])
    return f"local policy score={score_value}; signals={names}"


__all__ = [
    "CURRENCY_PATTERN",
    "VERSION_PATTERN",
    "YEAR_PATTERN",
    "collect_group_signals",
    "extract_public_domains",
    "fold_text",
    "make_text_profile",
    "normalize_text",
    "reason",
    "score",
]
