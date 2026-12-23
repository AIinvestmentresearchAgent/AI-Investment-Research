from research_system.database.connection import connect
from research_system.database.initialize import initialize_database
from research_system.database.migrations import migrate_to_v2
from research_system.database.schema import SCHEMA, SCHEMA_VERSION
from research_system.database.repository import get_record, update_article_classification
from research_system.news.classifier import classify


def test_v2_to_v3_preserves_article_and_source(tmp_path):
    path = tmp_path / "old.db"
    with connect(path) as connection:
        connection.executescript(SCHEMA)
        connection.execute("PRAGMA user_version = 1")
        migrate_to_v2(connection)
        connection.execute("INSERT INTO news_sources (name, website_url) VALUES (?, ?)", ("Test", "https://example.com/feed"))
        connection.execute("INSERT INTO news_articles (source_id, title, url, impact) VALUES (1, ?, ?, 'neutral')",
                           ("PPI report", "https://example.com/article"))
    initialize_database(path)
    initialize_database(path)
    update_article_classification(1, classify("PPI report"), path)
    article = get_record("news_articles", 1, path)
    assert article["url"] == "https://example.com/article"
    assert article["source_id"] == 1
    assert article["relevance"] == 8
    assert article["impact_assessment"] == "uncertain"
    with connect(path) as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
