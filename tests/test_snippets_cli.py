from minisearch.cli import main
from minisearch.snippets import make_snippet


def test_snippet_centers_on_matches_and_highlights():
    text = " ".join(["filler"] * 50) + " the claims were validated quickly " + " ".join(["end"] * 50)
    snip = make_snippet(text, ["claim", "validat"], width=10)
    assert "**claims**" in snip and "**validated**" in snip
    assert snip.startswith("… ") and snip.endswith(" …")


def test_snippet_short_text_has_no_ellipses():
    assert make_snippet("Hello world", ["world"]) == "Hello **world**"


def test_cli_index_search_stats(tmp_path, capsys):
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "a.md").write_text("# Heaps\nA binary heap supports push and pop in log time.")
    (docs / "b.md").write_text("# Hashing\nHash tables give constant time lookups.")
    idx = str(tmp_path / "t.idx.json.gz")

    assert main(["--index", idx, "index", str(docs)]) == 0
    assert "Indexed 2 files" in capsys.readouterr().out

    main(["--index", idx, "search", "heap"])
    out = capsys.readouterr().out
    assert "Heaps" in out and "Hashing" not in out and "1 results" in out

    main(["--index", idx, "search", "(cats"])
    assert "query error" in capsys.readouterr().err

    main(["--index", idx, "stats"])
    assert "documents:     2" in capsys.readouterr().out
