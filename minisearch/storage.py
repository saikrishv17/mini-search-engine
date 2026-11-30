"""Save/load the index as gzipped JSON."""

from __future__ import annotations

import gzip
import json
from pathlib import Path

from .index import InvertedIndex

FORMAT_VERSION = 1


def save(index: InvertedIndex, path: str | Path) -> None:
    payload = {
        "version": FORMAT_VERSION,
        "docs": [
            {"url": d.url, "title": d.title, "text": d.text}
            for d in sorted(index.docs.values(), key=lambda d: d.doc_id)
        ],
    }
    tmp = Path(f"{path}.tmp")
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        json.dump(payload, f)
    tmp.replace(path)  # atomic rename


def load(path: str | Path) -> InvertedIndex:
    with gzip.open(path, "rt", encoding="utf-8") as f:
        payload = json.load(f)
    if payload.get("version") != FORMAT_VERSION:
        raise ValueError(f"unsupported index format: {payload.get('version')!r}")
    index = InvertedIndex()
    for doc in payload["docs"]:
        index.add(doc["url"], doc["title"], doc["text"])
    return index
