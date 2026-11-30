"""Text normalization: lowercase, split, drop stopwords, stem."""

from __future__ import annotations

import re
from dataclasses import dataclass

_WORD_RE = re.compile(r"[a-z0-9]+(?:'[a-z]+)?")

STOPWORDS = frozenset(
    """
    a an and are as at be but by for from has have he her his i if in into is it
    its of on or our she so than that the their them then there these they this
    to was we were what when where which who will with you your
    """.split()
)


def stem(word: str) -> str:
    """Rule-based suffix stripping; keeps stems at least 3 letters long."""
    if len(word) <= 3 or word.isdigit():
        return word
    if word.endswith("'s"):
        word = word[:-2]
    rules = (
        ("ational", "ate"),
        ("ization", "ize"),
        ("fulness", "ful"),
        ("ousness", "ous"),
        ("iveness", "ive"),
        ("ments", "ment"),
        ("ies", "y"),
        ("sses", "ss"),
        ("ing", ""),
        ("edly", ""),
        ("ed", ""),
        ("ly", ""),
        ("es", "e"),
        ("s", ""),
    )
    for suffix, repl in rules:
        if word.endswith(suffix) and not (suffix == "s" and word.endswith("ss")):
            candidate = word[: -len(suffix)] + repl
            if len(candidate) >= 3:
                word = candidate
                break
    # running -> runn -> run
    if len(word) > 3 and word[-1] == word[-2] and word[-1] not in "aeiouls":
        word = word[:-1]
    return word


@dataclass(frozen=True)
class Token:
    term: str
    position: int


def tokenize(text: str, *, keep_stopwords: bool = False) -> list[Token]:
    """Positions count stopwords so phrase offsets stay correct."""
    tokens: list[Token] = []
    for pos, match in enumerate(_WORD_RE.finditer(text.lower())):
        word = match.group()
        if not keep_stopwords and word in STOPWORDS:
            continue
        tokens.append(Token(stem(word), pos))
    return tokens


def terms(text: str) -> list[str]:
    return [t.term for t in tokenize(text)]
