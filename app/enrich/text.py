"""Text normalization utilities for enrichment."""
from __future__ import annotations

import re
from typing import Iterable

URL_PATTERN = re.compile(r'https?://\S+')
HANDLE_PATTERN = re.compile(r'@\w+')
HASHTAG_PATTERN = re.compile(r'#\w+')


def normalize_text(text: str) -> str:
    """Basic tweet text normalization."""

    text = text.strip()
    text = URL_PATTERN.sub(' ', text)
    text = HANDLE_PATTERN.sub(' ', text)
    text = HASHTAG_PATTERN.sub(lambda m: m.group(0)[1:], text)
    text = re.sub(r'\s+', ' ', text).lower()
    return text.strip()


def extract_keywords(text: str, stopwords: Iterable[str] | None = None) -> list[str]:
    stopword_set = {w.lower() for w in (stopwords or [])}
    tokens = [token for token in re.split(r'\W+', text.lower()) if token]
    return [token for token in tokens if token not in stopword_set and len(token) > 2]


def strip_handles(text: str) -> str:
    """Remove @mentions while preserving other text and collapsing whitespace."""

    cleaned = HANDLE_PATTERN.sub(' ', text)
    cleaned = re.sub(r'\s+', ' ', cleaned)
    return cleaned.strip()


__all__ = ['normalize_text', 'extract_keywords', 'strip_handles']
