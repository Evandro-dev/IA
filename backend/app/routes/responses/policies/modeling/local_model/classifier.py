from __future__ import annotations

import hashlib
import math
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Protocol, Sequence, Tuple

from ...shared.text import fold_text, normalize_text
from ..learning import load_feedback_examples
from ..training_data import LOCAL_MODEL_EXAMPLES


_POLICY_FILE = Path(__file__).resolve()
_BACKEND_ROOT = _POLICY_FILE.parents[4]
_PROJECT_ROOT = _BACKEND_ROOT.parent


@dataclass(frozen=True)
class LocalPrediction:
    kind: str
    label: str
    confidence: float
    margin: float


@dataclass(frozen=True)
class EmbeddingBackendStatus:
    configured_backend: str
    active_backend: str
    dimensions: int
    model_path: str = ""
    fallback_reason: str = ""


class TextEmbedder(Protocol):
    backend_name: str
    model_path: str
    fallback_reason: str

    def embed(self, text: str) -> Tuple[float, ...]:
        ...


def _normalize_for_embedding(value: str) -> str:
    raw = unicodedata.normalize("NFKC", normalize_text(value)).casefold()
    folded = fold_text(raw)
    return f"{raw} {folded}".strip()


def _settings_value(name: str, default: object) -> object:
    try:
        from app.core.settings import settings

        return getattr(settings, name, default)
    except Exception:
        return default


def _embedding_dimensions() -> int:
    try:
        raw = int(_settings_value("OPENAI_POLICY_EMBEDDING_DIMENSIONS", 512) or 512)
    except Exception:
        raw = 512
    return max(64, min(raw, 4096))


def _embedding_backend() -> str:
    return str(_settings_value("OPENAI_POLICY_EMBEDDING_BACKEND", "hashing") or "hashing").strip().lower()


def _embedding_model_path() -> str:
    return str(_settings_value("OPENAI_POLICY_EMBEDDING_MODEL_PATH", "") or "").strip()


def _resolve_existing_model_path(value: str) -> str:
    raw = str(value or "").strip()
    if not raw:
        return ""

    path = Path(raw)
    if path.is_absolute():
        return str(path)

    for base in (Path.cwd(), _BACKEND_ROOT, _PROJECT_ROOT):
        candidate = base / path
        if candidate.exists():
            return str(candidate)

    backend_data_candidate = _BACKEND_ROOT / path
    return str(backend_data_candidate)


class HashingNgramEmbedder:
    backend_name = "hashing"
    model_path = ""

    def __init__(
        self,
        *,
        dimensions: int = 512,
        min_n: int = 2,
        max_n: int = 5,
        fallback_reason: str = "",
    ) -> None:
        self.dimensions = dimensions
        self.min_n = min_n
        self.max_n = max_n
        self.fallback_reason = fallback_reason

    def _ngrams(self, text: str) -> Iterable[str]:
        padded = f"  {_normalize_for_embedding(text)}  "
        if not padded.strip():
            return ()

        grams: List[str] = []
        for size in range(self.min_n, self.max_n + 1):
            if len(padded) <= size:
                grams.append(padded)
                continue
            grams.extend(padded[index : index + size] for index in range(len(padded) - size + 1))
        return grams

    def embed(self, text: str) -> Tuple[float, ...]:
        vector = [0.0] * self.dimensions

        for gram in self._ngrams(text):
            digest = hashlib.blake2b(gram.encode("utf-8"), digest_size=8).digest()
            raw = int.from_bytes(digest, "big")
            index = raw % self.dimensions
            vector[index] += 1.0

        norm = math.sqrt(sum(value * value for value in vector))
        if norm <= 0:
            return tuple(vector)
        return tuple(value / norm for value in vector)


class SentenceTransformerEmbedder:
    backend_name = "sentence_transformers"
    fallback_reason = ""

    def __init__(self, model_path: str) -> None:
        normalized_path = str(model_path or "").strip()
        if not normalized_path:
            raise ValueError("model_path is required for sentence_transformers")
        if not Path(normalized_path).exists():
            raise ValueError("model_path does not exist")

        from sentence_transformers import SentenceTransformer  # type: ignore

        self.model_path = normalized_path
        try:
            self.model = SentenceTransformer(normalized_path, local_files_only=True)
        except TypeError:
            self.model = SentenceTransformer(normalized_path)

    def embed(self, text: str) -> Tuple[float, ...]:
        encoded = self.model.encode(
            [_normalize_for_embedding(text)],
            normalize_embeddings=True,
            show_progress_bar=False,
        )[0]
        vector = tuple(float(value) for value in encoded)
        return _normalize_vector(vector)


@lru_cache(maxsize=1)
def get_policy_embedder() -> TextEmbedder:
    backend = _embedding_backend()
    if backend in {"sentence_transformers", "neural", "local_neural"}:
        model_path = _resolve_existing_model_path(_embedding_model_path())
        if not model_path:
            return HashingNgramEmbedder(
                dimensions=_embedding_dimensions(),
                fallback_reason="OPENAI_POLICY_EMBEDDING_MODEL_PATH is empty",
            )
        try:
            return SentenceTransformerEmbedder(model_path)
        except Exception as exc:
            return HashingNgramEmbedder(
                dimensions=_embedding_dimensions(),
                fallback_reason=f"{type(exc).__name__}: {exc}",
            )

    return HashingNgramEmbedder(dimensions=_embedding_dimensions())


def get_embedding_backend_status() -> EmbeddingBackendStatus:
    embedder = get_policy_embedder()
    probe = embedder.embed("backend probe")
    return EmbeddingBackendStatus(
        configured_backend=_embedding_backend(),
        active_backend=getattr(embedder, "backend_name", "unknown"),
        dimensions=len(probe),
        model_path=getattr(embedder, "model_path", ""),
        fallback_reason=getattr(embedder, "fallback_reason", ""),
    )


def _cosine(left: Sequence[float], right: Sequence[float]) -> float:
    return sum(a * b for a, b in zip(left, right))


def _normalize_vector(vector: Sequence[float]) -> Tuple[float, ...]:
    values = list(vector)
    norm = math.sqrt(sum(value * value for value in values))
    if norm <= 0:
        return tuple(values)
    return tuple(value / norm for value in values)


class CentroidTextClassifier:
    def __init__(
        self,
        examples: Sequence[Tuple[str, str, str]],
        *,
        embedder: Optional[TextEmbedder] = None,
    ) -> None:
        self.embedder = embedder or get_policy_embedder()
        sums: Dict[Tuple[str, str], List[float]] = {}
        counts: Dict[Tuple[str, str], int] = {}

        for kind, label, text in examples:
            key = (kind, label)
            vector = self.embedder.embed(text)
            if not vector:
                continue
            bucket = sums.setdefault(key, [0.0] * len(vector))
            if len(bucket) != len(vector):
                continue
            for index, value in enumerate(vector):
                bucket[index] += value
            counts[key] = counts.get(key, 0) + 1

        self.centroids = {
            key: _normalize_vector(value / max(1, counts[key]) for value in vector)
            for key, vector in sums.items()
        }

    def predict(self, *, kind: str, text: Optional[str]) -> LocalPrediction:
        query = self.embedder.embed(text or "")
        scores = [
            (label, _cosine(query, centroid))
            for (centroid_kind, label), centroid in self.centroids.items()
            if centroid_kind == kind
        ]
        if not scores:
            return LocalPrediction(kind=kind, label="", confidence=0.0, margin=0.0)

        scores.sort(key=lambda item: item[1], reverse=True)
        label, confidence = scores[0]
        if confidence <= 0:
            return LocalPrediction(kind=kind, label="", confidence=0.0, margin=0.0)
        runner_up = scores[1][1] if len(scores) > 1 else 0.0
        return LocalPrediction(
            kind=kind,
            label=label,
            confidence=round(max(0.0, confidence), 4),
            margin=round(max(0.0, confidence - runner_up), 4),
        )


@lru_cache(maxsize=1)
def get_local_classifier() -> CentroidTextClassifier:
    return CentroidTextClassifier(LOCAL_MODEL_EXAMPLES + load_feedback_examples())


def clear_local_classifier_cache() -> None:
    get_local_classifier.cache_clear()


def predict_local_label(*, kind: str, text: Optional[str]) -> LocalPrediction:
    return get_local_classifier().predict(kind=kind, text=text)


def clear_policy_embedding_cache() -> None:
    get_policy_embedder.cache_clear()


__all__ = [
    "CentroidTextClassifier",
    "EmbeddingBackendStatus",
    "HashingNgramEmbedder",
    "LocalPrediction",
    "SentenceTransformerEmbedder",
    "clear_local_classifier_cache",
    "clear_policy_embedding_cache",
    "get_embedding_backend_status",
    "get_local_classifier",
    "get_policy_embedder",
    "predict_local_label",
]
