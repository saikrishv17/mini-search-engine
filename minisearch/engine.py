"""Search API: parse -> match -> rank."""

from __future__ import annotations

from dataclasses import dataclass

from .index import Document, InvertedIndex
from .query import evaluate, parse, scoring_terms
from .ranking import rank


@dataclass
class Result:
    doc: Document
    score: float


class SearchEngine:
    def __init__(self, index: InvertedIndex | None = None):
        self.index = index or InvertedIndex()

    def add(self, url: str, title: str, text: str) -> int:
        return self.index.add(url, title, text)

    def search(self, query: str, top_k: int = 10) -> list[Result]:
        ast = parse(query)
        if ast is None:
            return []
        candidates = evaluate(ast, self.index)
        terms = scoring_terms(ast)
        if not terms:
            return [Result(self.index.docs[d], 0.0) for d in sorted(candidates)[:top_k]]
        return [
            Result(self.index.docs[d], s)
            for d, s in rank(self.index, candidates, terms, top_k)
        ]
