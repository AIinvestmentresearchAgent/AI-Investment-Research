"""Fetch and parse public feeds, preserving publisher-provided dates and links."""

from datetime import datetime, timezone
from html.parser import HTMLParser
import re

import feedparser
import httpx

from research_system.news.deduplication import canonicalize


class _Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.hidden += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self.hidden:
            self.hidden -= 1

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def plain_text(value: str) -> str:
    parser = _Text()
    parser.feed(value or "")
    return " ".join(" ".join(parser.parts).split())


def parse_feed(content: bytes) -> tuple[list[dict], list[str]]:
    feed = feedparser.parse(content)
    warnings = []
    if feed.get("bozo"):
        warnings.append(f"Feed parsing warning: {feed.get('bozo_exception')}")
    articles = []
    for entry in feed.entries:
        title, url = plain_text(entry.get("title", "")), entry.get("link", "").strip()
        try:
            canonical = canonicalize(url)
        except ValueError:
            warnings.append("Skipped an entry without a valid original URL")
            continue
        if not title:
            warnings.append("Skipped an entry without a headline")
            continue
        published = None
        # Do not substitute an updated date or the collection time for publication.
        if entry.get("published") and entry.get("published_parsed"):
            try:
                raw_date = entry.published.strip()
                if re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw_date):
                    published = raw_date
                else:
                    published = datetime(*entry.published_parsed[:6], tzinfo=timezone.utc).isoformat()
            except (ValueError, TypeError):
                warnings.append("An entry has an invalid publication date")
        articles.append({"title": title, "url": url, "canonical_url": canonical,
                         "summary": plain_text(entry.get("summary", ""))[:4000], "published_at": published})
    return articles, warnings


def fetch_feed(client: httpx.Client, url: str) -> tuple[list[dict], list[str]]:
    response = client.get(url)
    response.raise_for_status()
    return parse_feed(response.content)
