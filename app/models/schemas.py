"""Pydantic schemas used across the application."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class AuthorSchema(BaseModel):
    id: str
    name: str
    username: str
    description: Optional[str] = None
    followers_count: Optional[int] = 0
    following_count: Optional[int] = 0
    tweet_count: Optional[int] = 0
    listed_count: Optional[int] = 0
    verified: bool = False
    created_at: Optional[datetime] = None
    last_seen_at: datetime = Field(default_factory=datetime.utcnow)
    raw_payload: Dict[str, Any] = Field(default_factory=dict)


class TweetSchema(BaseModel):
    id: str
    author_id: str
    text: str
    created_at: datetime
    lang: Optional[str] = None
    like_count: Optional[int] = 0
    reply_count: Optional[int] = 0
    retweet_count: Optional[int] = 0
    quote_count: Optional[int] = 0
    impression_count: Optional[int] = None
    bucket_primary: Optional[str] = None
    bucket_secondary: Optional[str] = None
    bucket_confidence: Dict[str, float] = Field(default_factory=dict)
    sentiment_label: Optional[str] = None
    sentiment_score: Optional[float] = None
    sentiment_confidence: Optional[float] = None
    is_complaint: bool = False
    is_suggestion: bool = False
    insight_topics: list[str] = Field(default_factory=list)
    cleaned_text: Optional[str] = None
    raw_payload: Dict[str, Any] = Field(default_factory=dict)


class TweetEmbeddingSchema(BaseModel):
    tweet_id: str
    vector: bytes
    model_name: str


class IngestionStateSchema(BaseModel):
    endpoint: str
    last_tweet_id: Optional[str] = None
    last_run_at: Optional[datetime] = None
    remaining_quota: Optional[int] = None
    reset_at: Optional[datetime] = None


__all__ = [
    'AuthorSchema',
    'TweetSchema',
    'TweetEmbeddingSchema',
    'IngestionStateSchema',
]
