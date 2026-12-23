import json

import httpx

from research_system.agents.news_researcher import run_news_research, store_article
from research_system.database.repository import get_or_create_source, latest_news_run, recent_news
from research_system.news.deduplication import canonicalize
from research_system.news.sources import FeedSource


def test_store_once_and_preserve_original_url(database_path):
    source_id = get_or_create_source("Test publisher", "https://example.com/feed", database_path)
    url = "https://example.com/a?utm_source=rss"
    article = {"title": "Power grid expansion", "url": url, "canonical_url": canonicalize(url),
               "summary": "", "published_at": None}
    assert store_article(article, source_id, database_path)
    assert not store_article(article, source_id, database_path)
    stored = recent_news(path=database_path)[0]
    assert stored["url"] == url
    assert stored["published_at"] is None
    assert stored["retrieved_at"]
    assert json.loads(stored["themes"])


def test_failed_feed_is_recorded_and_other_feeds_continue(database_path):
    feed = b'<rss version="2.0"><channel><title>Test</title><item><title>Bank update</title><link>https://example.com/a</link></item></channel></rss>'
    def respond(request):
        return httpx.Response(503) if request.url.path == "/bad" else httpx.Response(200, content=feed)
    sources = [FeedSource("Bad", "https://example.com/bad", "", "Test"),
               FeedSource("Good", "https://example.com/good", "", "Test")]
    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        report = run_news_research(database_path, sources, client)
    assert report["feeds"][0]["status"] == "failed"
    assert report["feeds"][1]["saved"] == 1
    assert latest_news_run(database_path)["feeds"][0]["error"]
