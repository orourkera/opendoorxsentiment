"""Database models using SQLAlchemy 2.x Declarative."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import BigInteger, Boolean, Column, DateTime, Float, ForeignKey, Integer, JSON, LargeBinary, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Author(Base):
    __tablename__ = 'authors'

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    username: Mapped[str] = mapped_column(String(255))
    description: Mapped[Optional[str]] = mapped_column(Text(), nullable=True)
    followers_count: Mapped[Optional[int]] = mapped_column(Integer(), default=0)
    following_count: Mapped[Optional[int]] = mapped_column(Integer(), default=0)
    tweet_count: Mapped[Optional[int]] = mapped_column(Integer(), default=0)
    listed_count: Mapped[Optional[int]] = mapped_column(Integer(), default=0)
    verified: Mapped[bool] = mapped_column(Boolean(), default=False)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    raw_payload: Mapped[Dict[str, Any]] = mapped_column(JSON(), default=dict)

    tweets: Mapped[List['Tweet']] = relationship(back_populates='author', cascade='all, delete-orphan')


class Tweet(Base):
    __tablename__ = 'tweets'

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    author_id: Mapped[str] = mapped_column(ForeignKey('authors.id', ondelete='CASCADE'))
    text: Mapped[str] = mapped_column(Text())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    lang: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    like_count: Mapped[Optional[int]] = mapped_column(Integer(), default=0)
    reply_count: Mapped[Optional[int]] = mapped_column(Integer(), default=0)
    retweet_count: Mapped[Optional[int]] = mapped_column(Integer(), default=0)
    quote_count: Mapped[Optional[int]] = mapped_column(Integer(), default=0)
    impression_count: Mapped[Optional[int]] = mapped_column(Integer(), nullable=True)
    bucket_primary: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    bucket_secondary: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    bucket_confidence: Mapped[Dict[str, float]] = mapped_column(JSON(), default=dict)
    sentiment_label: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    sentiment_score: Mapped[Optional[float]] = mapped_column(Float(), nullable=True)
    sentiment_confidence: Mapped[Optional[float]] = mapped_column(Float(), nullable=True)
    is_complaint: Mapped[bool] = mapped_column(Boolean(), default=False, nullable=False)
    is_suggestion: Mapped[bool] = mapped_column(Boolean(), default=False, nullable=False)
    insight_topics: Mapped[List[str]] = mapped_column(JSON(), default=list)
    cleaned_text: Mapped[Optional[str]] = mapped_column(Text(), nullable=True)
    raw_payload: Mapped[Dict[str, Any]] = mapped_column(JSON(), default=dict)
    inserted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    author: Mapped[Author] = relationship(back_populates='tweets')
    embedding: Mapped[Optional['TweetEmbedding']] = relationship(back_populates='tweet', uselist=False, cascade='all, delete-orphan')
    cluster_memberships: Mapped[List['ClusterMember']] = relationship(back_populates='tweet', cascade='all, delete-orphan')


class TweetEmbedding(Base):
    __tablename__ = 'tweet_embeddings'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tweet_id: Mapped[str] = mapped_column(ForeignKey('tweets.id', ondelete='CASCADE'), unique=True)
    vector: Mapped[bytes] = mapped_column(LargeBinary)
    model_name: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    tweet: Mapped[Tweet] = relationship(back_populates='embedding')


class ClusterRun(Base):
    __tablename__ = 'cluster_runs'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    algorithm: Mapped[str] = mapped_column(String(64), default='bertopic')
    params: Mapped[Dict[str, Any]] = mapped_column(JSON(), default=dict)
    status: Mapped[str] = mapped_column(String(32), default='running')

    clusters: Mapped[List['Cluster']] = relationship(back_populates='run', cascade='all, delete-orphan')


class Cluster(Base):
    __tablename__ = 'clusters'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[int] = mapped_column(ForeignKey('cluster_runs.id', ondelete='CASCADE'))
    label: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    bucket_primary: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    bucket_secondary: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    keywords: Mapped[List[str]] = mapped_column(JSON(), default=list)
    size: Mapped[int] = mapped_column(Integer, default=0)
    avg_sentiment: Mapped[Optional[float]] = mapped_column(Float(), nullable=True)
    median_sentiment: Mapped[Optional[float]] = mapped_column(Float(), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    run: Mapped[ClusterRun] = relationship(back_populates='clusters')
    members: Mapped[List['ClusterMember']] = relationship(back_populates='cluster', cascade='all, delete-orphan')


class ClusterMember(Base):
    __tablename__ = 'cluster_members'

    cluster_id: Mapped[int] = mapped_column(ForeignKey('clusters.id', ondelete='CASCADE'), primary_key=True)
    tweet_id: Mapped[str] = mapped_column(ForeignKey('tweets.id', ondelete='CASCADE'), primary_key=True)
    topic_score: Mapped[Optional[float]] = mapped_column(Float(), nullable=True)

    cluster: Mapped[Cluster] = relationship(back_populates='members')
    tweet: Mapped[Tweet] = relationship(back_populates='cluster_memberships')


class InfluenceScore(Base):
    __tablename__ = 'influence_scores'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    author_id: Mapped[str] = mapped_column(ForeignKey('authors.id', ondelete='CASCADE'))
    window_start: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    window_end: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    follower_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    engagement_rate: Mapped[Optional[float]] = mapped_column(Float(), nullable=True)
    posting_frequency: Mapped[Optional[float]] = mapped_column(Float(), nullable=True)
    sentiment_weight: Mapped[Optional[float]] = mapped_column(Float(), nullable=True)
    composite_score: Mapped[float] = mapped_column(Float())
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class IngestionState(Base):
    __tablename__ = 'ingestion_state'

    endpoint: Mapped[str] = mapped_column(String(128), primary_key=True)
    last_tweet_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    last_run_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    remaining_quota: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    reset_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


__all__ = [
    'Base',
    'Author',
    'Tweet',
    'TweetEmbedding',
    'ClusterRun',
    'Cluster',
    'ClusterMember',
    'InfluenceScore',
    'IngestionState',
]
