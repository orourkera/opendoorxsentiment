"""Sentiment analysis utilities."""
from __future__ import annotations

import logging
from functools import lru_cache
from typing import Iterable, List, Sequence

from app.config.settings import get_settings
from app.enrich.text import normalize_text

logger = logging.getLogger(__name__)
_SETTINGS = get_settings()


class SentimentAnalyzer:
    """Thin wrapper around a Hugging Face sentiment pipeline."""

    def __init__(self, model_name: str | None = None, device: int = -1) -> None:
        self.model_name = model_name or _SETTINGS.sentiment_model_name
        self.device = device

    @lru_cache(maxsize=1)
    def _load_pipeline(self):
        from transformers import pipeline

        logger.info('Loading sentiment model %s', self.model_name)
        return pipeline(
            task='text-classification',
            model=self.model_name,
            tokenizer=self.model_name,
            top_k=None,
            device=self.device,
        )

    def score(self, text: str) -> tuple[str, float, float]:
        normalized = normalize_text(text)
        pipe = self._load_pipeline()
        outputs = pipe([normalized])[0]
        best = max(outputs, key=lambda item: item['score'])
        confidence = best['score']
        score_map = {
            'positive': 1.0,
            'neutral': 0.0,
            'negative': -1.0,
        }
        sentiment_score = score_map.get(best['label'].lower(), 0.0) * confidence
        return best['label'], sentiment_score, confidence

    def score_batch(self, texts: Sequence[str]) -> List[tuple[str, float, float]]:
        normalized = [normalize_text(text) for text in texts]
        pipe = self._load_pipeline()
        outputs = pipe(normalized)
        results: List[tuple[str, float, float]] = []
        for item in outputs:
            best = max(item, key=lambda score_entry: score_entry['score'])
            confidence = best['score']
            label = best['label']
            score_map = {
                'positive': 1.0,
                'neutral': 0.0,
                'negative': -1.0,
            }
            sentiment_score = score_map.get(label.lower(), 0.0) * confidence
            results.append((label, sentiment_score, confidence))
        return results


__all__ = ['SentimentAnalyzer']
