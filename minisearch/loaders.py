"""Text extraction from HTML and local files."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urldefrag, urljoin

SKIP_TAGS = {"script", "style", "noscript", "template", "svg"}
BLOCK_TAGS = {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "section", "article"}


@dataclass
class ParsedPage:
    title: str
    text: str
    links: list[str] = field(default_factory=list)


class _TextExtractor(HTMLParser):
    def __init__(self, base_url: str):
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        self.title_parts: list[str] = []
        self.text_parts: list[str] = []
        self.links: list[str] = []
        self._skip_depth = 0
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self._in_title = True
        elif tag in SKIP_TAGS:
            self._skip_depth += 1
        elif tag == "a":
            href = dict(attrs).get("href")
            if href and not href.startswith(("mailto:", "javascript:", "tel:")):
                self.links.append(urldefrag(urljoin(self.base_url, href)).url)
        if tag in BLOCK_TAGS:
            self.text_parts.append("\n")

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        elif tag in SKIP_TAGS and self._skip_depth:
            self._skip_depth -= 1

    def handle_data(self, data):
        if self._in_title:
            self.title_parts.append(data)
        elif not self._skip_depth:
            self.text_parts.append(data)


def parse_html(html: str, base_url: str = "") -> ParsedPage:
    p = _TextExtractor(base_url)
    p.feed(html)
    p.close()
    title = " ".join("".join(p.title_parts).split())
    lines = (" ".join(line.split()) for line in "".join(p.text_parts).splitlines())
    text = "\n".join(line for line in lines if line)
    return ParsedPage(title, text, list(dict.fromkeys(p.links)))


TEXT_SUFFIXES = {".txt", ".md", ".rst"}
HTML_SUFFIXES = {".html", ".htm"}


def iter_files(root: str | Path) -> Iterator[tuple[str, str, str]]:
    """Yield (url, title, text) for supported files under root."""
    root = Path(root)
    paths = [root] if root.is_file() else sorted(root.rglob("*"))
    for path in paths:
        suffix = path.suffix.lower()
        if not path.is_file() or suffix not in TEXT_SUFFIXES | HTML_SUFFIXES:
            continue
        raw = path.read_text(encoding="utf-8", errors="replace")
        url = path.resolve().as_uri()
        if suffix in HTML_SUFFIXES:
            page = parse_html(raw, url)
            yield url, page.title or path.stem, page.text
        else:
            title = _first_heading(raw)
            body = raw.lstrip().split("\n", 1)[1] if title and "\n" in raw.strip() else raw
            yield url, title or path.stem, body


def _first_heading(text: str) -> str | None:
    for line in text.splitlines():
        line = line.strip()
        if line:
            return line.lstrip("#").strip()[:120] or None
    return None
