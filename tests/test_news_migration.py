from research_system.database.connection import connect
from research_system.database.initialize import initialize_database
from research_system.database.schema import SCHEMA
from research_system.database.repository import get_record


def test_v1_records_survive_migration(tmp_path):
    path = tmp_path / "old.db"
    with connect(path) as connection:
        connection.executescript(SCHEMA)
        connection.execute("PRAGMA user_version = 1")
        connection.execute("INSERT INTO news_sources (name, website_url) VALUES (?, ?)", ("Test", "https://example.com"))
    initialize_database(path)
    initialize_database(path)
    assert get_record("news_sources", 1, path)["name"] == "Test"
