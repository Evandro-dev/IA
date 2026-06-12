from .semantic import PrototypeIntent, collect_prototype_signals
from .text import (
    CURRENCY_PATTERN,
    DOMAIN_PATTERN,
    VERSION_PATTERN,
    YEAR_PATTERN,
    collect_group_signals,
    extract_public_domains,
    fold_text,
    make_text_profile,
    normalize_text,
    reason,
    score,
)
from .types import AttachmentProfile, PolicySignal, TermGroup, TextProfile

__all__ = [
    "AttachmentProfile",
    "CURRENCY_PATTERN",
    "DOMAIN_PATTERN",
    "PolicySignal",
    "PrototypeIntent",
    "TermGroup",
    "TextProfile",
    "VERSION_PATTERN",
    "YEAR_PATTERN",
    "collect_group_signals",
    "collect_prototype_signals",
    "extract_public_domains",
    "fold_text",
    "make_text_profile",
    "normalize_text",
    "reason",
    "score",
]
