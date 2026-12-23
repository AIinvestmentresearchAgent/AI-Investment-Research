import sqlite3
import pytest
from research_system.database.migrations import migrate_to_v6
from research_system.database.initialize import initialize_database
from research_system.database.connection import connect
from research_system.news.v33c.run import snapshot, preservation_check


def test_v6_failure_rolls_back_prior_ddl(tmp_path):
    db=sqlite3.connect(tmp_path/"test.db")
    db.execute("CREATE TABLE contextual_evidence (id INTEGER)")
    db.execute("PRAGMA user_version=5")
    db.commit()
    with pytest.raises(sqlite3.OperationalError):
        with db:
            migrate_to_v6(db)
    assert db.execute("PRAGMA user_version").fetchone()[0]==5
    assert not db.execute("SELECT name FROM sqlite_master WHERE name='contextual_builds'").fetchall()
    db.close()


def test_preservation_allows_new_versions_but_detects_changed_rows(tmp_path):
    path=tmp_path/"test.db"
    initialize_database(path)
    with connect(path) as db:
        db.execute("INSERT INTO contextual_builds VALUES ('old','{}','test')")
    before=snapshot(path)
    with connect(path) as db:
        db.execute("INSERT INTO contextual_builds VALUES ('new','{}','test')")
    assert all(preservation_check(path,before).values())
    with connect(path) as db:
        db.execute("UPDATE contextual_builds SET manifest_json='changed' WHERE id='old'")
    assert not preservation_check(path,before)["contextual_builds"]
