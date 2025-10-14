"""Business bucket classification."""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

import numpy as np
import yaml

from app.config.settings import get_settings
from app.enrich.text import extract_keywords, normalize_text

logger = logging.getLogger(__name__)
_SETTINGS = get_settings()


@dataclass
class BucketScore:
    bucket: str
    score: float


class BucketClassifier:
    """Hybrid keyword similarity classifier for business buckets."""

    def __init__(self, config_path: Path | None = None) -> None:
        self.config_path = config_path or _SETTINGS.bucket_config
        with self.config_path.open('r', encoding='utf-8') as fh:
            data = yaml.safe_load(fh)
        self.buckets: Dict[str, Dict[str, List[str]]] = data.get('buckets', {})
        self.keyword_vectors = self._build_keyword_vectors()

    def _build_keyword_vectors(self) -> Dict[str, np.ndarray]:
        vocab: Dict[str, int] = {}
        for payload in self.buckets.values():
            for kw in payload.get('keywords', []):
                token = kw.lower()
                if token not in vocab:
                    vocab[token] = len(vocab)
        vectors: Dict[str, np.ndarray] = {}
        for bucket, payload in self.buckets.items():
            vec = np.zeros(len(vocab), dtype=np.float32)
            for kw in payload.get('keywords', []):
                idx = vocab[kw.lower()]
                vec[idx] = 1.0
            vectors[bucket] = vec
        self.vocab = vocab
        return vectors

    def classify(self, text: str, handles: Iterable[str] | None = None) -> Tuple[str | None, Dict[str, float]]:
        normalized = normalize_text(text)
        tokens = extract_keywords(normalized)
        token_vec = np.zeros(len(self.vocab), dtype=np.float32)
        for token in tokens:
            if token in self.vocab:
                token_vec[self.vocab[token]] += 1
        scores: Dict[str, float] = {}
        for bucket, vec in self.keyword_vectors.items():
            if not vec.any():
                continue
            score = float(np.dot(token_vec, vec) / (np.linalg.norm(vec) or 1.0))
            scores[bucket] = score

        handles = {handle.lower().lstrip('@') for handle in (handles or [])}
        for bucket, payload in self.buckets.items():
            bucket_handles = {h.lower().lstrip('@') for h in payload.get('handles', [])}
            if handles & bucket_handles:
                scores[bucket] = scores.get(bucket, 0.0) + 0.5

        if not scores:
            return None, {}

        best_bucket = max(scores, key=scores.get)
        best_score = scores[best_bucket]
        secondary_bucket = None
        if len(scores) > 1:
            sorted_scores = sorted(scores.items(), key=lambda item: item[1], reverse=True)
            secondary_bucket = sorted_scores[1][0]
            scores = dict(sorted_scores)

        if best_score < 0.5:
            return None, scores

        return best_bucket, scores

    def serialize_scores(self, scores: Dict[str, float]) -> Dict[str, float]:
        return {bucket: round(score, 4) for bucket, score in scores.items()}


__all__ = ['BucketClassifier', 'BucketScore']
