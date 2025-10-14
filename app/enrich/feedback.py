"""Heuristics to detect complaints, suggestions, and topics in tweets."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List


@dataclass
class FeedbackResult:
    is_complaint: bool
    is_suggestion: bool
    topics: List[str]


COMPLAINT_KEYWORDS = {
    'fee', 'fees', 'closing cost', 'closing costs', 'expensive', 'overpriced', 'ripoff', 'rip off',
    'pain', 'annoying', 'frustrated', 'frustrating', 'slow', 'difficult', 'hard',
    'problem', 'issue', 'lose money', 'losing money', 'burn cash', 'worry', 'concern',
    'below market', 'too little', 'not enough', 'high friction', 'scared', 'rob', 'zombie',
}

SUGGESTION_KEYWORDS = {
    'should', 'need to', 'need', 'needs to', 'would love', 'would be', 'could', 'maybe',
    'offer', 'provide', 'feature', 'add', 'idea', 'consider', 'improve', 'make it',
    'allow', 'let us', 'why not', 'cater', 'collaborate', 'customize', 'track', 'token',
    'bitcoin', 'first time', 'incentive', 'lease', 'rent', 'ability', 'please', 'if they',
}

TOPIC_KEYWORDS = {
    'fees_and_costs': {'fee', 'fees', 'closing cost', 'closing costs', 'service fee', 'cost', 'price', 'below market'},
    'mortgage_process': {'mortgage', 'loan', 'lender', 'assumable', 'assume', 'rate', 'financing', 'underwrite', 'm bs', 'm bs'},
    'product_ideas': {'token', 'bitcoin', 'customize', 'feature', 'idea', 'app', 'dashboard', 'first time', 'builder', 'rent', 'lease', 'ai', 'track', 'bundle'},
}


def _contains_keyword(text: str, keywords: Iterable[str]) -> bool:
    lowered = text.lower()
    return any(keyword in lowered for keyword in keywords)


def detect_feedback(text: str, sentiment_score: float | None) -> FeedbackResult:
    lowered = text.lower()
    is_complaint = False
    is_suggestion = False

    if sentiment_score is not None and sentiment_score <= -0.3:
        is_complaint = True
    elif _contains_keyword(lowered, COMPLAINT_KEYWORDS):
        is_complaint = True

    if _contains_keyword(lowered, SUGGESTION_KEYWORDS):
        is_suggestion = True

    topics: List[str] = []
    for topic, keywords in TOPIC_KEYWORDS.items():
        if _contains_keyword(lowered, keywords):
            topics.append(topic)

    if is_suggestion and not topics:
        topics.append('product_ideas')
    if is_complaint and not topics:
        topics.append('general_sentiment')

    return FeedbackResult(is_complaint=is_complaint, is_suggestion=is_suggestion, topics=topics)


__all__ = ['detect_feedback', 'FeedbackResult']
