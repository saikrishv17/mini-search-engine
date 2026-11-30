"""Positional inverted index: term -> doc_id -> positions."""

from __future__ import annotations

from dataclasses import dataclass, field

from .tokenizer import tokenize


@dataclass
class Document:
    doc_id: int
    url: str
    title: str
    text: str
    length: int


@dataclass
class InvertedIndex:
    postings: dict[str, dict[int, list[int]]] = field(default_factory=dict)
    docs: dict[int, Document] = field(default_factory=dict)
    _next_id: int = 0
    _total_length: int = 0
    _url_to_id: dict[str, int] = field(default_factory=dict)

    def add(self, url: str, title: str, text: str) -> int:
        """Index a document; re-adding a URL replaces it."""
        if url in self._url_to_id:
            self.remove(self._url_to_id[url])

        doc_id = self._next_id
        self._next_id += 1

        tokens = tokenize(f"{title}\n{text}")
        for tok in tokens:
            self.postings.setdefault(tok.term, {}).setdefault(doc_id, []).append(
                tok.position
            )

        self.docs[doc_id] = Document(doc_id, url, title, text, len(tokens))
        self._url_to_id[url] = doc_id
        self._total_length += len(tokens)
        return doc_id

    def remove(self, doc_id: int) -> None:
        doc = self.docs.pop(doc_id)
        del self._url_to_id[doc.url]
        self._total_length -= doc.length
        empty = []
        for term, plist in self.postings.items():
            if plist.pop(doc_id, None) is not None and not plist:
                empty.append(term)
        for term in empty:
            del self.postings[term]

    @property
    def num_docs(self) -> int:
        return len(self.docs)

    @property
    def avg_doc_length(self) -> float:
        return self._total_length / self.num_docs if self.docs else 0.0

    def doc_freq(self, term: str) -> int:
        return len(self.postings.get(term, {}))

    def term_freq(self, term: str, doc_id: int) -> int:
        return len(self.postings.get(term, {}).get(doc_id, ()))

    def docs_with(self, term: str) -> set[int]:
        return set(self.postings.get(term, {}))

    def positions(self, term: str, doc_id: int) -> list[int]:
        return self.postings.get(term, {}).get(doc_id, [])

    def all_doc_ids(self) -> set[int]:
        return set(self.docs)
