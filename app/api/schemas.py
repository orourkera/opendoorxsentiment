"""Response schemas for API."""
from __future__ import annotations

from datetime import datetime
from typing import Dict, Optional

from pydantic import BaseModel


class AuthorOut(BaseModel):
    id: str
    name: str
    username: str
    followers_count: Optional[int]
    verified: bool


class TweetOut(BaseModel):
    id: str
    text: str
    created_at: datetime
    sentiment_label: Optional[str]
    sentiment_score: Optional[float]
    bucket_primary: Optional[str]
    bucket_confidence: Dict[str, float]
    is_complaint: bool
    is_suggestion: bool
    insight_topics: list[str]
    cleaned_text: Optional[str]
    author: AuthorOut


class ClusterOut(BaseModel):
    id: int
    label: Optional[str]
    size: int
    bucket_primary: Optional[str]
    bucket_secondary: Optional[str]
    keywords: list[str]
    avg_sentiment: Optional[float]
    median_sentiment: Optional[float]
    created_at: datetime


class ClusterDetailOut(ClusterOut):
    top_tweets: list[TweetOut]


class InfluenceOut(BaseModel):
    author_id: str
    followers_count: Optional[int]
    composite_score: float
    engagement_rate: Optional[float]
    posting_frequency: Optional[float]
    sentiment_weight: Optional[float]
    window_start: datetime
    window_end: datetime


__all__ = ['TweetOut', 'ClusterOut', 'ClusterDetailOut', 'InfluenceOut', 'AuthorOut']
