"""Query construction for X search endpoints."""
from __future__ import annotations

import yaml
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

from app.config.settings import get_settings

_SETTINGS = get_settings()


@dataclass
class BucketQuery:
    name: str
    query: str
    description: str


BASE_BRAND_QUERY = '(Opendoor OR "Open Door" OR #Opendoor) lang:en -is:retweet'


def load_bucket_config(path: Path | None = None) -> Dict[str, Dict[str, List[str]]]:
    path = path or _SETTINGS.bucket_config
    with path.open('r', encoding='utf-8') as fh:
        data = yaml.safe_load(fh)
    return data.get('buckets', {})


def build_bucket_query(bucket_name: str, bucket_payload: Dict[str, List[str]]) -> BucketQuery:
    keywords = bucket_payload.get('keywords', [])
    handles = bucket_payload.get('handles', [])

    keyword_clause = ' OR '.join(f'"{kw}"' if ' ' in kw else kw for kw in keywords)
    handle_clause = ' OR '.join(f'@{handle}' for handle in handles if not handle.startswith('@'))

    clauses: List[str] = [BASE_BRAND_QUERY]
    if keyword_clause:
        clauses.append(f'({keyword_clause})')
    if handle_clause:
        clauses.append(f'({handle_clause})')

    combined_query = ' '.join(clauses)

    description = f'Bucket query targeting {bucket_name} conversations'

    return BucketQuery(name=bucket_name, query=combined_query, description=description)


def load_bucket_queries() -> List[BucketQuery]:
    config = load_bucket_config()
    return [build_bucket_query(name, payload) for name, payload in config.items()]


__all__ = ['BucketQuery', 'load_bucket_queries']
