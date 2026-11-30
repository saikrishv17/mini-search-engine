"""Result snippets with highlighted query terms."""

from __future__ import annotations

import re

from .tokenizer import STOPWORDS, stem

_WORD = re.compile(r"\S+")
_STRIP = re.compile(r"^[^\w]+|[^\w]+$")


def make_snippet(
    text: str, query_terms: list[str], width: int = 30, mark: tuple[str, str] = ("**", "**")
) -> str:
    """Pick the `width`-word window covering the most distinct query terms."""
    words = _WORD.findall(text)
    if not words:
        return ""
    wanted = set(query_terms)

    def term_of(w: str) -> str | None:
        core = _STRIP.sub("", w).lower()
        if not core or core in STOPWORDS:
            return None
        t = stem(core)
        return t if t in wanted else None

    hits = [term_of(w) for w in words]

    best_start, best_count = 0, -1
    for start in range(0, max(1, len(words) - width + 1)):
        count = len({h for h in hits[start : start + width] if h})
        if count > best_count:
            best_start, best_count = start, count

    window = range(best_start, min(len(words), best_start + width))
    out = [f"{mark[0]}{words[i]}{mark[1]}" if hits[i] else words[i] for i in window]
    prefix = "… " if best_start > 0 else ""
    suffix = " …" if window.stop < len(words) else ""
    return prefix + " ".join(out) + suffix
