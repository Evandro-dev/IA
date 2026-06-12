from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Optional

from ...modeling.local_model import predict_local_label
from ...shared.semantic import collect_prototype_signals
from ...shared.text import (
    CURRENCY_PATTERN,
    VERSION_PATTERN,
    YEAR_PATTERN,
    collect_group_signals,
    extract_public_domains,
    make_text_profile,
    reason,
    score,
)
from ...shared.types import PolicySignal, TextProfile
from ..platforms import extract_platform_domains
from ..prototypes import WEB_PROTOTYPES
from ..terms import FORCE_HIGH_SIGNAL_NAMES, WEB_TERM_GROUPS


def _is_short_definition_question(profile: TextProfile) -> bool:
    prefixes = (
        "defina ",
        "define ",
        "o que e ",
        "que es ",
        "what is ",
        "who is ",
        "quem e ",
        "qual e ",
        "quando ",
        "where is ",
        "onde fica ",
    )
    return len(profile.current_words) <= 10 and profile.current_folded.startswith(prefixes)


def _local_model_signal(profile: TextProfile) -> tuple[Any, Optional[PolicySignal]]:
    prediction = predict_local_label(kind="web", text=profile.current)
    if prediction.confidence < 0.22:
        return prediction, None

    details = (f"{prediction.confidence:.2f}", f"m={prediction.margin:.2f}")
    if prediction.label == "web_high":
        return prediction, PolicySignal(
            "local_model_web_high",
            round(4.0 * prediction.confidence, 2),
            details,
        )
    if prediction.label == "web_medium":
        return prediction, PolicySignal(
            "local_model_web_medium",
            round(1.4 * prediction.confidence, 2),
            details,
        )
    if prediction.label == "web_low":
        return prediction, PolicySignal(
            "local_model_web_low",
            round(-1.2 * prediction.confidence, 2),
            details,
        )
    return prediction, None


def _collect_web_signals(profile: TextProfile, domains: list[str]) -> tuple[list[PolicySignal], Any]:
    signals = collect_group_signals(profile, WEB_TERM_GROUPS)
    signals.extend(collect_prototype_signals(profile, WEB_PROTOTYPES))

    local_prediction, model_signal = _local_model_signal(profile)
    if model_signal:
        signals.append(model_signal)

    if domains:
        signals.append(PolicySignal("explicit_domain", 1.6, tuple(domains)))
        if any(domain in {"youtube.com", "spotify.com", "soundcloud.com"} for domain in domains):
            signals.append(PolicySignal("media_platform_filter", 1.1, tuple(domains)))
    if VERSION_PATTERN.search(profile.current):
        signals.append(PolicySignal("version_reference", 1.3))
    if CURRENCY_PATTERN.search(profile.current) or CURRENCY_PATTERN.search(profile.current_folded):
        signals.append(PolicySignal("price_or_currency", 1.5))

    years = [int(item) for item in YEAR_PATTERN.findall(profile.current) if item.isdigit()]
    current_year = datetime.now().year
    if any(year >= current_year - 1 for year in years):
        signals.append(PolicySignal("recent_year", 1.2, tuple(str(year) for year in years[:3])))

    if _is_short_definition_question(profile):
        signals.append(PolicySignal("narrow_question", -1.0))

    return signals, local_prediction


def _choose_search_context_size(
    *,
    profile: TextProfile,
    domains: list[str],
    signals: list[PolicySignal],
    score_value: float,
    local_prediction: Any,
) -> str:
    signal_names = {signal.name for signal in signals}

    if (
        "school_or_academic_research" in signal_names
        and not domains
        and not CURRENCY_PATTERN.search(profile.current)
        and not VERSION_PATTERN.search(profile.current)
    ):
        return "medium"
    if "creative_without_search" in signal_names and score_value <= 0.5:
        return "low"
    if "creative_without_search" in signal_names and local_prediction.label == "web_high":
        return "low"
    if signal_names & FORCE_HIGH_SIGNAL_NAMES and score_value >= 2.5:
        return "high"
    if score_value >= 4.0:
        return "high"
    if "deep_research" in signal_names and score_value >= 2.4:
        return "high"
    if "media_platform_filter" in signal_names:
        return "medium"
    if (
        local_prediction.label == "web_low"
        and local_prediction.confidence >= 0.55
        and score_value <= 4.0
        and not {"school_or_academic_research", "comparison"} & signal_names
    ):
        return "low"
    if local_prediction.label == "web_medium" and local_prediction.confidence >= 0.3:
        return "medium"
    if local_prediction.label == "web_low" and local_prediction.confidence >= 0.4 and score_value <= 0.2:
        return "low"
    if score_value <= 0.2 and _is_short_definition_question(profile):
        return "low"
    if score_value < 0.8 and len(profile.current_words) <= 6:
        return "low"
    return "medium"


def decide_web_search_policy(
    *,
    user_text: Optional[str] = None,
    context_text: Optional[str] = None,
) -> Dict[str, Any]:
    profile = make_text_profile(user_text, context_text)
    domains = list(
        dict.fromkeys(
            extract_public_domains(profile.current) + extract_platform_domains(profile)
        )
    )[:4]
    signals, local_prediction = _collect_web_signals(profile, domains)
    score_value = score(signals)
    size = _choose_search_context_size(
        profile=profile,
        domains=domains,
        signals=signals,
        score_value=score_value,
        local_prediction=local_prediction,
    )
    confidence = min(0.95, max(0.55, 0.62 + abs(score_value) * 0.06))
    return {
        "search_context_size": size,
        "allowed_domains": domains,
        "confidence": round(confidence, 2),
        "reason": reason(signals, score_value=score_value),
    }


__all__ = ["decide_web_search_policy"]
