"""BM25 ranking."""

from __future__ import annotations

import heapq
import math
from collections.abc import Iterable

from .index import InvertedIndex

K1 = 1.5
B = 0.75


def idf(index: InvertedIndex, term: str) -> float:
    n, df = index.num_docs, index.doc_freq(term)
    return math.log((n - df + 0.5) / (df + 0.5) + 1)


def bm25_score(
    index: InvertedIndex, doc_id: int, terms: Iterable[str], k1: float = K1, b: float = B
) -> float:
    doc_len = index.docs[doc_id].length
    avgdl = index.avg_doc_length or 1.0
    score = 0.0
    for term in terms:
        tf = index.term_freq(term, doc_id)
        if tf == 0:
            continue
        norm = tf + k1 * (1 - b + b * doc_len / avgdl)
        score += idf(index, term) * tf * (k1 + 1) / norm
    return score


def rank(
    index: InvertedIndex, candidates: Iterable[int], terms: list[str], top_k: int = 10
) -> list[tuple[int, float]]:
    """Return the top_k (doc_id, score) pairs; ties go to the lower doc_id."""
    unique_terms = list(dict.fromkeys(terms))
    scored = ((bm25_score(index, d, unique_terms), d) for d in candidates)
    best = heapq.nlargest(top_k, scored, key=lambda sd: (sd[0], -sd[1]))
    return [(d, s) for s, d in best]
