"""Breadth-first crawler that respects robots.txt and stays on one host."""

from __future__ import annotations

import time
import urllib.request
import urllib.robotparser
from collections import deque
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from urllib.parse import urlsplit

from .loaders import ParsedPage, parse_html

USER_AGENT = "minisearch/0.1 (+https://github.com/saikrishv17/mini-search-engine)"


@dataclass
class FetchResult:
    url: str
    status: int
    content_type: str
    body: str


Fetcher = Callable[[str], FetchResult]


def http_fetch(url: str, timeout: float = 10.0) -> FetchResult:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        ctype = resp.headers.get("Content-Type", "")
        charset = resp.headers.get_content_charset() or "utf-8"
        body = resp.read(2_000_000).decode(charset, errors="replace")
        return FetchResult(resp.geturl(), resp.status, ctype, body)


class Crawler:
    def __init__(
        self,
        max_pages: int = 50,
        delay: float = 0.5,
        same_host: bool = True,
        fetch: Fetcher = http_fetch,
        sleep: Callable[[float], None] = time.sleep,
    ):
        self.max_pages = max_pages
        self.delay = delay
        self.same_host = same_host
        self.fetch = fetch
        self.sleep = sleep
        self._robots: dict[str, urllib.robotparser.RobotFileParser | None] = {}
        self.errors: list[tuple[str, str]] = []

    def _allowed(self, url: str) -> bool:
        parts = urlsplit(url)
        origin = f"{parts.scheme}://{parts.netloc}"
        if origin not in self._robots:
            rp = urllib.robotparser.RobotFileParser()
            try:
                res = self.fetch(origin + "/robots.txt")
                rp.parse(res.body.splitlines() if res.status == 200 else [])
                self._robots[origin] = rp
            except Exception:
                self._robots[origin] = None
        rp = self._robots[origin]
        return rp is None or rp.can_fetch(USER_AGENT, url)

    def crawl(self, start_url: str) -> Iterator[tuple[str, ParsedPage]]:
        start_host = urlsplit(start_url).netloc
        queue = deque([start_url])
        seen = {start_url}
        fetched = 0

        while queue and fetched < self.max_pages:
            url = queue.popleft()
            if not self._allowed(url):
                continue
            if fetched:
                self.sleep(self.delay)
            try:
                res = self.fetch(url)
            except Exception as exc:
                self.errors.append((url, str(exc)))
                continue
            fetched += 1
            if res.status != 200 or "html" not in res.content_type:
                continue

            page = parse_html(res.body, res.url)
            yield res.url, page

            for link in page.links:
                parts = urlsplit(link)
                if parts.scheme not in ("http", "https"):
                    continue
                if self.same_host and parts.netloc != start_host:
                    continue
                if link not in seen:
                    seen.add(link)
                    queue.append(link)
