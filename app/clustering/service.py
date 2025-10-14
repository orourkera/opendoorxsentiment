"""Clustering and aggregation service."""
from __future__ import annotations

import logging
import os
from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Dict, List, Optional

from app.config.settings import get_settings

_SETTINGS = get_settings()
_NUMBA_CACHE_DIR = _SETTINGS.data_dir / 'numba_cache'
_NUMBA_CACHE_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault('NUMBA_CACHE_DIR', str(_NUMBA_CACHE_DIR))

_HF_CACHE_DIR = _SETTINGS.data_dir / 'hf_cache'
_HF_CACHE_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault('TRANSFORMERS_CACHE', str(_HF_CACHE_DIR))
os.environ.setdefault('HUGGINGFACE_HUB_CACHE', str(_HF_CACHE_DIR))

import numpy as np
from bertopic import BERTopic
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import repository
from app.models.db import Cluster, ClusterMember, ClusterRun
logger = logging.getLogger(__name__)


class ClusteringService:
    def __init__(self, session: AsyncSession, *, min_topic_size: int = 5) -> None:
        self.session = session
        self.min_topic_size = min_topic_size

    async def run(self, *, limit: int = 2000, since: Optional[datetime] = None) -> int:
        records = await repository.get_embeddings_for_clustering(self.session, since=since, limit=limit)
        if not records:
            logger.info('No embeddings available for clustering')
            return 0
        tweets, embeddings = zip(*records)
        vectors = np.stack([np.frombuffer(emb.vector, dtype=np.float32) for emb in embeddings])
        texts = [tweet.text for tweet in tweets]

        run = ClusterRun(status='running', algorithm='bertopic', params={'min_topic_size': self.min_topic_size})
        self.session.add(run)
        await self.session.flush()

        topic_model = BERTopic(min_topic_size=self.min_topic_size, calculate_probabilities=True)
        topics, probabilities = topic_model.fit_transform(texts, embeddings=vectors)
        topic_info = topic_model.get_topic_info()

        topic_members: Dict[int, List[int]] = defaultdict(list)
        for idx, topic_id in enumerate(topics):
            if topic_id == -1:
                continue
            topic_members[topic_id].append(idx)

        for topic_row in topic_info.itertuples():
            topic_id = topic_row.Topic
            if topic_id == -1:
                continue
            member_indices = topic_members.get(topic_id, [])
            if len(member_indices) < 1:
                continue
            keywords = [term for term, _ in topic_model.get_topic(topic_id)[:10]]
            bucket_counts = Counter(
                filter(None, [tweets[idx].bucket_primary for idx in member_indices])
            )
            bucket_primary = bucket_counts.most_common(1)[0][0] if bucket_counts else None
            bucket_secondary = (
                bucket_counts.most_common(2)[1][0]
                if bucket_counts and len(bucket_counts) > 1
                else None
            )
            sentiments = [tweets[idx].sentiment_score for idx in member_indices if tweets[idx].sentiment_score is not None]
            avg_sentiment = float(np.mean(sentiments)) if sentiments else None
            median_sentiment = float(np.median(sentiments)) if sentiments else None

            cluster = Cluster(
                run_id=run.id,
                label=topic_row.Name,
                bucket_primary=bucket_primary,
                bucket_secondary=bucket_secondary,
                keywords=keywords,
                size=len(member_indices),
                avg_sentiment=avg_sentiment,
                median_sentiment=median_sentiment,
            )
            self.session.add(cluster)
            await self.session.flush()

            for idx in member_indices:
                probability = float(probabilities[idx].max()) if probabilities is not None else None
                self.session.add(
                    ClusterMember(
                        cluster_id=cluster.id,
                        tweet_id=tweets[idx].id,
                        topic_score=probability,
                    )
                )

        run.status = 'completed'
        run.completed_at = datetime.now(timezone.utc)
        await self.session.commit()
        logger.info('Clustering run %s completed with %s clusters', run.id, len(topic_members))
        return len(topic_members)


__all__ = ['ClusteringService']
