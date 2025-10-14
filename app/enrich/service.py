"""Enrichment pipeline applying sentiment, embeddings, and bucket tagging."""
from __future__ import annotations

import logging
from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.db import repository
from app.enrich.buckets import BucketClassifier
from app.enrich.embeddings import EmbeddingModel
from app.enrich.sentiment import SentimentAnalyzer
from app.enrich.feedback import detect_feedback
from app.enrich.text import strip_handles
from app.models.schemas import TweetEmbeddingSchema

logger = logging.getLogger(__name__)


class EnrichmentService:
    def __init__(
        self,
        session: AsyncSession,
        *,
        sentiment: Optional[SentimentAnalyzer] = None,
        embeddings: Optional[EmbeddingModel] = None,
        bucket_classifier: Optional[BucketClassifier] = None,
    ) -> None:
        self.session = session
        self.sentiment = sentiment or SentimentAnalyzer()
        self.embedding_model = embeddings or EmbeddingModel()
        self.bucket_classifier = bucket_classifier or BucketClassifier()

    async def run(self, batch_size: int = 64) -> None:
        await self._apply_sentiment(batch_size)
        await self._apply_embeddings(batch_size)

    async def _apply_sentiment(self, batch_size: int) -> None:
        tweets = await repository.get_tweets_missing_sentiment(self.session, limit=batch_size)
        if not tweets:
            logger.info('No tweets pending sentiment enrichment')
            return
        contents = [tweet.text for tweet in tweets]
        results = self.sentiment.score_batch(contents)
        for tweet, (label, score, confidence) in zip(tweets, results):
            handles = [tweet.author.username] if tweet.author else []
            bucket, scores = self.bucket_classifier.classify(tweet.text, handles)
            tweet.sentiment_label = label
            tweet.sentiment_score = score
            tweet.sentiment_confidence = confidence
            if bucket:
                tweet.bucket_primary = bucket
            tweet.bucket_confidence = scores
            feedback = detect_feedback(tweet.text, score)
            tweet.is_complaint = feedback.is_complaint
            tweet.is_suggestion = feedback.is_suggestion
            tweet.insight_topics = feedback.topics
            tweet.cleaned_text = strip_handles(tweet.text)
        await self.session.commit()
        logger.info('Applied sentiment to %s tweets', len(tweets))

    async def _apply_embeddings(self, batch_size: int) -> None:
        tweets = await repository.get_tweets_missing_embeddings(self.session, limit=batch_size)
        if not tweets:
            logger.info('No tweets pending embeddings')
            return
        contents = [tweet.text for tweet in tweets]
        vectors = self.embedding_model.encode(contents)
        embeddings: List[TweetEmbeddingSchema] = []
        for tweet, vector in zip(tweets, vectors):
            embeddings.append(
                TweetEmbeddingSchema(tweet_id=tweet.id, vector=vector.tobytes(), model_name=self.embedding_model.model_name)
            )
        await repository.save_embeddings(self.session, embeddings)
        logger.info('Saved embeddings for %s tweets', len(embeddings))


__all__ = ['EnrichmentService']
