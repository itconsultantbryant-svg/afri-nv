"""Lightweight semantic relevance ranking for remembered chat history.

Uses normalized token overlap (with a small recency tie-breaker) to surface
related prior conversations and turns instead of relying only on the most
recent titles. Deterministic, org-scoped data only, and never fabricates
context that was not recorded.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

_STOPWORDS = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "can",
        "do",
        "for",
        "from",
        "how",
        "i",
        "in",
        "is",
        "it",
        "me",
        "my",
        "of",
        "on",
        "or",
        "our",
        "please",
        "show",
        "tell",
        "the",
        "to",
        "us",
        "was",
        "what",
        "when",
        "where",
        "which",
        "who",
        "why",
        "will",
        "with",
        "you",
    }
)
_WORD = re.compile(r"[a-z0-9_]+")


def tokenize(text: str) -> set[str]:
    return {
        word
        for word in _WORD.findall((text or "").lower())
        if len(word) > 1 and word not in _STOPWORDS
    }


def relevance_score(query_tokens: set[str], text: str) -> float:
    """Overlap of content tokens weighted toward distinctive shared terms."""
    if not query_tokens:
        return 0.0
    candidate = tokenize(text)
    if not candidate:
        return 0.0
    shared = query_tokens & candidate
    if not shared:
        return 0.0
    # Recall (how much of the query is covered) plus precision (how focused
    # the candidate is) so long blobs do not dominate short relevant turns.
    recall = len(shared) / len(query_tokens)
    precision = len(shared) / len(candidate)
    return round(recall * 0.7 + precision * 0.3, 6)


def rank_relevant(
    query: str,
    items: list[dict[str, Any]],
    *,
    limit: int = 3,
    recency_weight: float = 0.05,
) -> list[dict[str, Any]]:
    """Rank ``{"text": ..., "updated_at": datetime | None}`` dicts by relevance.

    Returns only items with a positive lexical match, highest score first;
    recency breaks ties among equally relevant items.
    """
    query_tokens = tokenize(query)
    if not query_tokens or not items:
        return []
    dates = [
        item.get("updated_at") for item in items if isinstance(item.get("updated_at"), datetime)
    ]
    newest = max(dates) if dates else None
    oldest = min(dates) if dates else None
    span = (newest - oldest).total_seconds() if newest and oldest else 0

    scored: list[tuple[float, int, dict[str, Any]]] = []
    for index, item in enumerate(items):
        score = relevance_score(query_tokens, str(item.get("text") or ""))
        if score <= 0:
            continue
        updated = item.get("updated_at")
        if isinstance(updated, datetime) and span > 0 and newest is not None:
            score += recency_weight * ((updated - oldest).total_seconds() / span)
        scored.append((score, index, item))
    scored.sort(key=lambda row: (-row[0], row[1]))
    return [row[2] for row in scored[:limit]]
