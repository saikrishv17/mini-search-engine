# minisearch

A small full-text search engine built from scratch in Python. It has no third-party runtime dependencies.

It crawls websites or reads local files, builds a positional inverted index, and ranks results with BM25. It supports boolean and phrase queries.

```
$ minisearch index examples/docs
Indexed 5 files -> minisearch.idx.json.gz (5 docs total)

$ minisearch search '"priority queue" -sorting'
 1. Graph search  [2.12]
    … Dijkstra's algorithm extends BFS to weighted graphs with a **priority** …
 2. Binary heaps  [1.72]
    … Heaps power **priority** **queues,** …
```

## Features

- **Tokenizer**: lowercasing, stopword removal, and a small rule-based stemmer (`running` and `runs` both become `run`).
- **Positional inverted index**: maps term → document → positions. Re-indexing a URL replaces the old copy.
- **BM25 ranking** (k1 = 1.5, b = 0.75), with heap-based top-k selection.
- **Query language** via a recursive-descent parser:
  `cats dogs` (AND) · `cats OR dogs` · `cats -dogs` / `NOT dogs` · `"exact phrase"` · `(a OR b) c`
- **Crawler**: breadth-first, same-host only, honors `robots.txt`, rate-limited, page cap.
- **Persistence**: gzipped JSON, written atomically. Uses no pickle, so loading an index can't run arbitrary code.
- **Snippets**: picks the window with the most query terms and highlights the matches.

## Usage

```bash
pip install -e ".[dev]"

minisearch index ./notes                       # .txt, .md, .rst, .html
minisearch crawl https://example.com --max-pages 30
minisearch search 'heap OR hash' -k 5
minisearch shell                               # interactive prompt
minisearch stats
```

## How it works

```
text ─▶ tokenizer ─▶ inverted index ──┐
                                      ├─▶ candidate docs ─▶ BM25 ─▶ top-k ─▶ snippets
query ─▶ lexer ─▶ parser ─▶ AST ─▶ evaluate
```

| Module | Responsibility |
|---|---|
| `tokenizer.py` | normalize text into `(term, position)` tokens |
| `index.py` | postings lists, document stats |
| `query.py` | lex/parse queries to an AST; evaluate with set operations; phrase matching on positions |
| `ranking.py` | BM25 scoring and top-k |
| `crawler.py`, `loaders.py` | fetch pages and extract text, title, and links |
| `storage.py` | save and load the index |
| `snippets.py`, `cli.py` | presentation |

**Design notes**

- Phrase matching keeps the gaps left by removed stopwords. `"bank of america"` is stored as `bank@0, america@2`, so it doesn't match "bank america".
- Boolean AND intersects the smallest posting set first.
- Only documents are saved to disk. Postings are rebuilt on load, which keeps the file small and means tokenizer changes take effect on reload.
- The crawler's `fetch` and `sleep` are injected, so its tests run offline and instantly.

## Tests

```bash
pytest -q
```
