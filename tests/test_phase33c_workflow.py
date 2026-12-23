from datetime import date
from research_system.database.initialize import initialize_database
from research_system.database.connection import connect
from research_system.news.v33c.assessment import assess
from research_system.news.v33c.run import store, weights
from research_system.news.v33c.fingerprint import manifest,digest


def test_store_links_and_idempotence(tmp_path):
    path=tmp_path/"test.db"
    initialize_database(path)
    with connect(path) as db:
        db.execute("INSERT INTO news_sources(name,website_url) VALUES ('Test','https://example.org')")
        db.execute("INSERT INTO news_articles(source_id,title,url) VALUES (1,'Central bank cuts interest rates','https://example.org/a')")
        a=dict(db.execute("SELECT * FROM news_articles").fetchone())
        m=manifest()
        build=digest(m)
        db.execute("INSERT INTO contextual_builds VALUES (?,?,?)",(build,"{}","test"))
        r=assess(a,date(2026,12,21),weights())
        assert store(db,a,r,build,"test")
        assert not store(db,a,r,build,"test")
        assert db.execute("SELECT count(*) FROM contextual_components").fetchone()[0]==6
        assert db.execute("SELECT count(*) FROM mechanism_evidence").fetchone()[0]>0
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
