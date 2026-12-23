from research_system.news.deduplication import canonicalize


def test_tracking_and_fragment_are_ignored():
    assert canonicalize("https://EXAMPLE.com/story?utm_source=feed&id=2#top") == "https://example.com/story?id=2"
    assert canonicalize("https://example.com/story?id=3") != canonicalize("https://example.com/story?id=2")
