from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PolicySignal:
    name: str
    weight: float
    evidence: tuple[str, ...] = ()


@dataclass(frozen=True)
class TermGroup:
    name: str
    weight: float
    terms: tuple[str, ...]
    context_weight: float = 0.35


@dataclass(frozen=True)
class TextProfile:
    current: str
    context: str
    current_folded: str
    context_folded: str
    current_words: tuple[str, ...]


@dataclass(frozen=True)
class AttachmentProfile:
    count: int
    total_bytes: int
    max_bytes: int
    extensions: tuple[str, ...]


__all__ = [
    "AttachmentProfile",
    "PolicySignal",
    "TermGroup",
    "TextProfile",
]
