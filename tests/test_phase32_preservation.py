import sqlite3

import pytest

from research_system.database.assessments import assess_all, save_assessment
from research_system.database.connection import connect
from research_system.database.initialize import initialize_database
from research_system.database.migrations import migrate_to_v2, migrate_to_v3
from research_system.database.schema import SCHEMA
from research_system.news.assessment import assess
from research_system.validation.preservation import create_verified_backup, snapshot, verify_backup


def legacy_database(path):
    with connect(path) as db:
        db.executescript(SCHEMA)
        migrate_to_v2(db)
        db.commit()
        migrate_to_v3(db)
        db.execute("INSERT INTO news_sources(name,website_url) VALUES ('Source','https://example.com/feed')")
        db.execute("INSERT INTO news_articles(source_id,title,url) VALUES (1,'Old article','https://example.com/a')")


def test_backup_restore_and_additive_migration(tmp_path):
    path = tmp_path / "old.db"
    legacy_database(path)
    before = snapshot(path)
    backup = create_verified_backup(path)
    assert verify_backup(path, backup) == before
    initialize_database(path, verified_backup=backup)
    after = snapshot(path)
    assert all(after[k] == v for k, v in before.items())
    assert assess_all(path) == 1
    assert assess_all(path) == 0
    assert snapshot(path)["news_articles"] == before["news_articles"]


def test_failed_migration_rolls_back_all_new_tables(tmp_path):
    path = tmp_path / "old.db"
    legacy_database(path)
    with connect(path) as db:
        db.execute("CREATE TABLE assessment_components (conflict INTEGER)")
    backup = create_verified_backup(path)
    before = snapshot(path)
    with pytest.raises(sqlite3.OperationalError):
        initialize_database(path, verified_backup=backup)
    assert snapshot(path) == before
    with connect(path) as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == 3


def test_mismatched_backup_is_rejected(tmp_path):
    path = tmp_path / "old.db"
    legacy_database(path)
    backup = create_verified_backup(path)
    with connect(path) as db:
        db.execute("INSERT INTO news_sources(name,website_url) VALUES ('New','https://example.com/new')")
    with pytest.raises(RuntimeError, match="does not match"):
        initialize_database(path, verified_backup=backup)
    with connect(path) as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == 3


def test_assessment_idempotent_and_original_unchanged(tmp_path):
    path = tmp_path / "old.db"
    legacy_database(path)
    initialize_database(path)
    with connect(path) as db:
        a = dict(db.execute("SELECT * FROM news_articles").fetchone())
    r = assess(a)
    assert save_assessment(1, r, path)
    assert not save_assessment(1, r, path)
    with connect(path) as db:
        assert dict(db.execute("SELECT * FROM news_articles").fetchone()) == a
        assert db.execute("SELECT COUNT(*) FROM assessment_components").fetchone()[0] == 6
