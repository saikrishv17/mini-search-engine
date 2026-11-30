"""Command-line interface.

    minisearch index ./docs                 index local .txt/.md/.html files
    minisearch crawl https://example.com    crawl a site and index it
    minisearch search '"phrase" OR word'    run a query
    minisearch shell                        interactive search prompt
    minisearch stats                        index statistics
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from .crawler import Crawler
from .engine import SearchEngine
from .index import InvertedIndex
from .loaders import iter_files
from .query import QuerySyntaxError, parse, scoring_terms
from .snippets import make_snippet
from .storage import load, save

DEFAULT_INDEX = "minisearch.idx.json.gz"


def _open(path: str) -> SearchEngine:
    return SearchEngine(load(path) if Path(path).exists() else InvertedIndex())


def _print_results(engine: SearchEngine, query: str, top_k: int, color: bool) -> None:
    try:
        start = time.perf_counter()
        results = engine.search(query, top_k)
        elapsed_ms = (time.perf_counter() - start) * 1000
    except QuerySyntaxError as exc:
        print(f"query error: {exc}", file=sys.stderr)
        return
    if not results:
        print("No results.")
        return
    mark = ("\033[1;33m", "\033[0m") if color else ("**", "**")
    terms = scoring_terms(parse(query))
    for rank_no, r in enumerate(results, 1):
        print(f"{rank_no:>2}. {r.doc.title or '(untitled)'}  [{r.score:.2f}]")
        print(f"    {r.doc.url}")
        print(f"    {make_snippet(r.doc.text, terms, mark=mark)}\n")
    print(f"{len(results)} results in {elapsed_ms:.1f} ms")


def cmd_index(args) -> int:
    engine = _open(args.index)
    count = 0
    for url, title, text in iter_files(args.path):
        engine.add(url, title, text)
        count += 1
    save(engine.index, args.index)
    print(f"Indexed {count} files -> {args.index} ({engine.index.num_docs} docs total)")
    return 0


def cmd_crawl(args) -> int:
    engine = _open(args.index)
    crawler = Crawler(max_pages=args.max_pages, delay=args.delay)
    count = 0
    for url, page in crawler.crawl(args.url):
        engine.add(url, page.title, page.text)
        count += 1
        print(f"  [{count}] {url}")
    save(engine.index, args.index)
    for url, err in crawler.errors:
        print(f"  ! {url}: {err}", file=sys.stderr)
    print(f"Crawled {count} pages -> {args.index}")
    return 0


def cmd_search(args) -> int:
    engine = _open(args.index)
    _print_results(engine, args.query, args.top, sys.stdout.isatty())
    return 0


def cmd_shell(args) -> int:
    engine = _open(args.index)
    print(f"{engine.index.num_docs} docs loaded. Empty line or Ctrl-D to quit.")
    while True:
        try:
            query = input("search> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if not query:
            return 0
        _print_results(engine, query, args.top, sys.stdout.isatty())


def cmd_stats(args) -> int:
    idx = _open(args.index).index
    print(f"documents:     {idx.num_docs}")
    print(f"unique terms:  {len(idx.postings)}")
    print(f"avg doc len:   {idx.avg_doc_length:.1f} terms")
    top = sorted(idx.postings, key=idx.doc_freq, reverse=True)[:10]
    print("most common:   " + ", ".join(f"{t}({idx.doc_freq(t)})" for t in top))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="minisearch", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--index", default=DEFAULT_INDEX, help="index file (default: %(default)s)")
    sub = p.add_subparsers(dest="command", required=True)

    s = sub.add_parser("index", help="index local files")
    s.add_argument("path")
    s.set_defaults(func=cmd_index)

    s = sub.add_parser("crawl", help="crawl and index a website")
    s.add_argument("url")
    s.add_argument("--max-pages", type=int, default=50)
    s.add_argument("--delay", type=float, default=0.5, help="seconds between requests")
    s.set_defaults(func=cmd_crawl)

    for name, func in (("search", cmd_search), ("shell", cmd_shell)):
        s = sub.add_parser(name, help=f"{name} the index")
        if name == "search":
            s.add_argument("query")
        s.add_argument("-k", "--top", type=int, default=10)
        s.set_defaults(func=func)

    s = sub.add_parser("stats", help="show index statistics")
    s.set_defaults(func=cmd_stats)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
