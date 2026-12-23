from research_system.news.collector import parse_feed


def test_parse_rss_and_missing_publication_date():
    # Synthetic feed used only in tests.
    feed = b'''<rss version="2.0"><channel><title>Test</title>
    <item><title>Grid update</title><link>https://example.com/a</link>
    <description>&lt;p&gt;Test summary&lt;/p&gt;</description></item>
    <item><title>Second</title><link>https://example.com/b</link>
    <pubDate>Mon, 01 Jan 2024 12:00:00 GMT</pubDate></item></channel></rss>'''
    articles, warnings = parse_feed(feed)
    assert not warnings
    assert articles[0]["published_at"] is None
    assert articles[0]["summary"] == "Test summary"
    assert articles[1]["published_at"] == "2024-01-01T12:00:00+00:00"


def test_skip_invalid_link():
    articles, warnings = parse_feed(b'<rss version="2.0"><channel><title>Test</title><item><title>Test</title><link>ftp://example.com/a</link></item></channel></rss>')
    assert not articles
    assert warnings


def test_atom_updated_is_not_publication_date():
    feed = b'<feed xmlns="http://www.w3.org/2005/Atom"><title>Test</title><entry><title>Test</title><link href="https://example.com/a"/><updated>2024-01-01T12:00:00Z</updated></entry></feed>'
    articles, _ = parse_feed(feed)
    assert articles[0]["published_at"] is None
