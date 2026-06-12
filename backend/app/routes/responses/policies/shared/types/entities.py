from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class PolicySignal:
    name: str
    weight: float
    evidence: Tuple[str, ...] = ()


@dataclass(frozen=True)
class TermGroup:
    name: str
    weight: float
    terms: Tuple[str, ...]
    context_weight: float = 0.35


@dataclass(frozen=True)
class TextProfile:
    current: str
    context: str
    current_folded: str
    context_folded: str
    current_words: Tuple[str, ...]


@dataclass(frozen=True)
class AttachmentProfile:
    count: int
    total_bytes: int
    max_bytes: int
    extensions: Tuple[str, ...]


__all__ = [
    "AttachmentProfile",
    "PolicySignal",
    "TermGroup",
    "TextProfile",
]
