import sqlite3

import pytest

from research_system.database.initialize import initialize_database
from research_system.database.repository import get_record, list_records, record_counts, save_record


def test_save_and_retrieve_linked_records(database_path):
    # Fictional text is used only in a temporary test database.
    source_id = save_record("news_sources", {"name": "Test publisher", "website_url": "https://example.com"}, database_path)
    article_id = save_record("news_articles", {
        "source_id": source_id, "title": "Test article", "url": "https://example.com/article"
    }, database_path)
    assert get_record("news_articles", article_id, database_path)["source_id"] == source_id
    assert list_records("news_articles", path=database_path)[0]["title"] == "Test article"
    initialize_database(database_path)
    assert record_counts(database_path)["news_articles"] == 1


def test_missing_parent_is_rejected(database_path):
    with pytest.raises(sqlite3.IntegrityError):
        save_record("news_articles", {"source_id": 999, "title": "Test", "url": "https://example.com/test"}, database_path)


def test_unknown_fields_and_tables_are_rejected(database_path):
    with pytest.raises(ValueError):
        save_record("unknown", {"name": "Test"}, database_path)
    with pytest.raises(ValueError):
        save_record("news_sources", {"unexpected": "Test"}, database_path)
    assert get_record("news_sources", 999, database_path) is None
