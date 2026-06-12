from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List, Sequence, Set

from ..text import fold_text, normalize_text
from ..types import PolicySignal, TextProfile


@dataclass(frozen=True)
class PrototypeIntent:
    name: str
    weight: float
    examples: tuple[str, ...]
    threshold: float = 0.28
    context_weight: float = 0.35


def _char_ngrams(value: str, *, n: int = 3) -> Set[str]:
    text = f"  {fold_text(value)}  "
    if not text.strip():
        return set()
    if len(text) <= n:
        return {text}
    return {text[index : index + n] for index in range(len(text) - n + 1)}


def _dice_similarity(left: Set[str], right: Set[str]) -> float:
    if not left or not right:
        return 0.0
    overlap = len(left & right)
    return (2.0 * overlap) / (len(left) + len(right))


def _best_example_match(text: str, examples: Iterable[str]) -> tuple[float, str]:
    query_grams = _char_ngrams(text)
    best_score = 0.0
    best_example = ""

    for example in examples:
        current_score = _dice_similarity(query_grams, _char_ngrams(example))
        if current_score > best_score:
            best_score = current_score
            best_example = normalize_text(example)

    return best_score, best_example


def collect_prototype_signals(
    profile: TextProfile,
    prototypes: Sequence[PrototypeIntent],
) -> List[PolicySignal]:
    signals: List[PolicySignal] = []

    for prototype in prototypes:
        current_score, current_example = _best_example_match(
            profile.current_folded,
            prototype.examples,
        )
        context_score, context_example = _best_example_match(
            profile.context_folded,
            prototype.examples,
        )

        if current_score >= prototype.threshold:
            signals.append(
                PolicySignal(
                    f"semantic_{prototype.name}",
                    round(prototype.weight * current_score, 2),
                    (current_example[:64], f"{current_score:.2f}"),
                )
            )
            continue

        if context_score >= prototype.threshold:
            signals.append(
                PolicySignal(
                    f"semantic_{prototype.name}_context",
                    round(prototype.weight * prototype.context_weight * context_score, 2),
                    (context_example[:64], f"{context_score:.2f}"),
                )
            )

    return signals


__all__ = [
    "PrototypeIntent",
    "collect_prototype_signals",
]
