"""Query parsing and evaluation.

Syntax: implicit AND, OR, NOT / -term, "phrases", and parentheses.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .index import InvertedIndex
from .tokenizer import tokenize


class QuerySyntaxError(ValueError):
    pass


@dataclass(frozen=True)
class Term:
    term: str


@dataclass(frozen=True)
class Phrase:
    # (term, offset); offsets keep stopword gaps
    parts: tuple[tuple[str, int], ...]


@dataclass(frozen=True)
class And:
    children: tuple[Node, ...]


@dataclass(frozen=True)
class Or:
    children: tuple[Node, ...]


@dataclass(frozen=True)
class Not:
    child: Node


Node = Term | Phrase | And | Or | Not


_LEX_RE = re.compile(r'\s*(?:(\()|(\))|"([^"]*)"|(-)(?=\S)|([^\s()"]+))')


def _lex(text: str) -> list[tuple[str, str]]:
    tokens: list[tuple[str, str]] = []
    pos = 0
    text = text.rstrip()
    while pos < len(text):
        m = _LEX_RE.match(text, pos)
        if not m or m.end() == pos:
            raise QuerySyntaxError(f"unexpected character at {pos}: {text[pos:]!r}")
        lparen, rparen, phrase, minus, word = m.groups()
        if lparen:
            tokens.append(("LPAREN", lparen))
        elif rparen:
            tokens.append(("RPAREN", rparen))
        elif phrase is not None:
            tokens.append(("PHRASE", phrase))
        elif minus:
            tokens.append(("NOT", minus))
        elif word in ("AND", "OR", "NOT"):
            tokens.append((word, word))
        else:
            tokens.append(("WORD", word))
        pos = m.end()
    if text.count('"') % 2:
        raise QuerySyntaxError("unclosed quote")
    return tokens


class _Parser:
    def __init__(self, tokens: list[tuple[str, str]]):
        self.tokens = tokens
        self.i = 0

    def peek(self) -> str | None:
        return self.tokens[self.i][0] if self.i < len(self.tokens) else None

    def take(self) -> tuple[str, str]:
        tok = self.tokens[self.i]
        self.i += 1
        return tok

    def parse(self) -> Node | None:
        node = self.or_expr()
        if self.peek() is not None:
            raise QuerySyntaxError(f"unexpected {self.tokens[self.i][1]!r}")
        return node

    def or_expr(self) -> Node | None:
        children = [self.and_expr()]
        while self.peek() == "OR":
            self.take()
            children.append(self.and_expr())
        return _combine(Or, children)

    def and_expr(self) -> Node | None:
        children = [self.not_expr()]
        while self.peek() in ("AND", "NOT", "WORD", "PHRASE", "LPAREN"):
            if self.peek() == "AND":
                self.take()
            children.append(self.not_expr())
        return _combine(And, children)

    def not_expr(self) -> Node | None:
        if self.peek() == "NOT":
            self.take()
            child = self.not_expr()
            return Not(child) if child is not None else None
        return self.atom()

    def atom(self) -> Node | None:
        kind = self.peek()
        if kind is None:
            raise QuerySyntaxError("query ended unexpectedly")
        _, value = self.take()
        if kind == "LPAREN":
            node = self.or_expr()
            if self.peek() != "RPAREN":
                raise QuerySyntaxError("missing ')'")
            self.take()
            return node
        if kind == "WORD":
            toks = tokenize(value)
            return _phrase_or_term(toks)
        if kind == "PHRASE":
            return _phrase_or_term(tokenize(value))
        raise QuerySyntaxError(f"unexpected {value!r}")


def _phrase_or_term(toks) -> Node | None:
    if not toks:
        return None
    if len(toks) == 1:
        return Term(toks[0].term)
    base = toks[0].position
    return Phrase(tuple((t.term, t.position - base) for t in toks))


def _combine(cls, children: list[Node | None]) -> Node | None:
    kept = [c for c in children if c is not None]
    if not kept:
        return None
    if len(kept) == 1:
        return kept[0]
    return cls(tuple(kept))


def parse(text: str) -> Node | None:
    """Return the query AST, or None if the query is empty."""
    tokens = _lex(text)
    if not tokens:
        return None
    return _Parser(tokens).parse()


def evaluate(node: Node, index: InvertedIndex) -> set[int]:
    if isinstance(node, Term):
        return index.docs_with(node.term)
    if isinstance(node, Phrase):
        return _match_phrase(node, index)
    if isinstance(node, And):
        # intersect smallest sets first
        positives = [c for c in node.children if not isinstance(c, Not)]
        negatives = [c for c in node.children if isinstance(c, Not)]
        if positives:
            sets = sorted((evaluate(c, index) for c in positives), key=len)
            result = set.intersection(*sets)
        else:
            result = index.all_doc_ids()
        for neg in negatives:
            result -= evaluate(neg.child, index)
        return result
    if isinstance(node, Or):
        return set().union(*(evaluate(c, index) for c in node.children))
    if isinstance(node, Not):
        return index.all_doc_ids() - evaluate(node.child, index)
    raise TypeError(f"unknown node {node!r}")


def _match_phrase(phrase: Phrase, index: InvertedIndex) -> set[int]:
    terms = [t for t, _ in phrase.parts]
    candidates = set.intersection(*(index.docs_with(t) for t in terms))
    matches = set()
    first_term, first_off = phrase.parts[0]
    for doc_id in candidates:
        position_sets = {t: set(index.positions(t, doc_id)) for t in terms}
        for start in index.positions(first_term, doc_id):
            base = start - first_off
            if all(base + off in position_sets[t] for t, off in phrase.parts):
                matches.add(doc_id)
                break
    return matches


def scoring_terms(node: Node | None) -> list[str]:
    """Terms used for ranking (anything not under NOT)."""
    if node is None or isinstance(node, Not):
        return []
    if isinstance(node, Term):
        return [node.term]
    if isinstance(node, Phrase):
        return [t for t, _ in node.parts]
    return [t for c in node.children for t in scoring_terms(c)]
