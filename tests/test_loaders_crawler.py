from minisearch.crawler import Crawler, FetchResult
from minisearch.loaders import iter_files, parse_html


def test_parse_html_extracts_title_text_and_links():
    html = """
    <html><head><title> My  Page </title><style>.x{color:red}</style></head>
    <body><h1>Hello</h1><p>World &amp; friends</p>
    <script>var hidden = 1;</script>
    <a href="/about#team">About</a> <a href="mailto:x@y.z">mail</a>
    <a href="/about">dup</a></body></html>
    """
    page = parse_html(html, "https://example.com/index.html")
    assert page.title == "My Page"
    assert "Hello" in page.text and "World & friends" in page.text
    assert "hidden" not in page.text and "color" not in page.text
    assert page.links == ["https://example.com/about"]


def test_iter_files_reads_supported_types(tmp_path):
    (tmp_path / "notes.md").write_text("# Graph theory\nDijkstra is greedy.")
    (tmp_path / "page.html").write_text("<title>Web</title><p>hello web</p>")
    (tmp_path / "image.png").write_bytes(b"\x89PNG")
    docs = {title: text for _, title, text in iter_files(tmp_path)}
    assert set(docs) == {"Graph theory", "Web"}
    assert docs["Web"] == "hello web"


SITE = {
    "http://site.test/robots.txt": "User-agent: *\nDisallow: /private",
    "http://site.test/": '<title>Home</title><a href="/a">a</a> <a href="/private/x">p</a>'
    '<a href="http://other.test/">ext</a>',
    "http://site.test/a": '<title>A</title><a href="/b">b</a><a href="/">home</a>',
    "http://site.test/b": "<title>B</title>leaf page",
    "http://site.test/private/x": "<title>Secret</title>",
}


def fake_fetch(url):
    if url not in SITE:
        return FetchResult(url, 404, "text/html", "")
    ctype = "text/plain" if url.endswith("robots.txt") else "text/html"
    return FetchResult(url, 200, ctype, SITE[url])


def test_crawler_bfs_respects_robots_and_host():
    crawler = Crawler(fetch=fake_fetch, sleep=lambda s: None)
    titles = [page.title for _, page in crawler.crawl("http://site.test/")]
    assert titles == ["Home", "A", "B"]  # BFS order, no /private, no other host


def test_crawler_max_pages():
    crawler = Crawler(max_pages=2, fetch=fake_fetch, sleep=lambda s: None)
    assert len(list(crawler.crawl("http://site.test/"))) == 2


def test_crawler_records_errors_and_continues():
    def flaky(url):
        if url.endswith("/a"):
            raise TimeoutError("timed out")
        return fake_fetch(url)

    crawler = Crawler(fetch=flaky, sleep=lambda s: None)
    titles = [p.title for _, p in crawler.crawl("http://site.test/")]
    assert titles == ["Home"]
    assert crawler.errors == [("http://site.test/a", "timed out")]
