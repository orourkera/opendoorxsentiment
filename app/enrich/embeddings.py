"""Embedding utilities."""
from __future__ import annotations

import logging
from functools import lru_cache
from typing import Sequence

import numpy as np

from app.config.settings import get_settings
from app.enrich.text import normalize_text

logger = logging.getLogger(__name__)
_SETTINGS = get_settings()


class EmbeddingModel:
    """Wrapper around sentence-transformer models."""

    def __init__(self, model_name: str | None = None, *, device: str = 'cpu') -> None:
        self.model_name = model_name or _SETTINGS.embedding_model_name
        self.device = device

    @property
    @lru_cache(maxsize=1)
    def model(self):  # type: ignore[override]
        from sentence_transformers import SentenceTransformer

        logger.info('Loading embedding model %s', self.model_name)
        return SentenceTransformer(self.model_name, device=self.device)

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        normalized = [normalize_text(text) for text in texts]
        embeddings = self.model.encode(normalized, convert_to_numpy=True, show_progress_bar=False)
        return embeddings.astype(np.float32)


__all__ = ['EmbeddingModel']
