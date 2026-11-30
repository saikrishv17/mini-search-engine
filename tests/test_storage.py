import gzip
import json

import pytest

from minisearch.engine import SearchEngine
from minisearch.storage import load, save


def test_round_trip(tmp_path):
    engine = SearchEngine()
    engine.add("u1", "First", "alpha beta gamma")
    engine.add("u2", "Second", "beta delta")
    path = tmp_path / "test.idx.json.gz"

    save(engine.index, path)
    reloaded = SearchEngine(load(path))

    assert reloaded.index.num_docs == 2
    assert [r.doc.url for r in reloaded.search("beta")] == [
        r.doc.url for r in engine.search("beta")
    ]
    assert not (tmp_path / "test.idx.json.gz.tmp").exists()


def test_rejects_unknown_version(tmp_path):
    path = tmp_path / "bad.gz"
    with gzip.open(path, "wt") as f:
        json.dump({"version": 99, "docs": []}, f)
    with pytest.raises(ValueError):
        load(path)
