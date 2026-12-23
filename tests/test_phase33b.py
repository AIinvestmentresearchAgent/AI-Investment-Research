"""Phase 3.3B regression tests using isolated synthetic text and temporary databases."""
from datetime import date
import sqlite3

import pytest

from research_system.database.migrations import migrate_to_v5
from research_system.news.v33.interpret import assess, dates
from research_system.news.v33.scoring import score
from research_system.news.v33.scope import input_hash, verify_article
from research_system.news.v33.sources import ready_for_pilot
from research_system.validation.preservation import snapshot, verify_backup
from research_system.database.initialize import initialize_database
from research_system.database.schema import SCHEMA_VERSION


def article(title, summary=""):
    return {"id": 1, "source_id": 1, "title": title, "summary": summary,
            "url": "https://example.org/news/test", "published_at": None,
            "retrieved_at": "2026-01-01", "canonical_url": None}


def test_event_and_conditional_effect():
    result = assess(article("Regulator approves drug application"), date(2026, 1, 1))
    assert result["primary_event"] == "Government policy"
    assert result["effects"] and "may" in result["effects"][0]["interpretation"]
    assert result["interpretation_confidence"] != "high"


def test_negation_is_not_a_reported_decision():
    result = assess(article("Regulator has not approved drug application"))
    assert not result["effects"]
    assert result["relevance_decision"] == "insufficient"


def test_administrative_and_unknown_are_distinct():
    assert assess(article("Handbook of definitions"))["relevance_decision"] == "not relevant"
    result = assess(article("General information"))
    assert result["relevance_decision"] == "insufficient"
    assert result["scoring"]["research_priority"]["value"] is None
    assert result["scoring"]["research_priority"]["max"] > result["scoring"]["research_priority"]["min"]


def test_dates_keep_provenance_and_reject_future():
    result = dates({"published_at": "2027-01-01", "summary": "Event date: 2020-01-01"}, None, date(2026, 1, 1))
    assert result["provenance"] == "event"
    assert result["freshness"] == 0
    assert result["future_publication"]
    assert dates({}, None, date(2026, 1, 1))["freshness"] is None


def test_scope_rejects_changed_input():
    a = article("Original")
    scope = {1: input_hash(a)}
    verify_article(a, scope)
    with pytest.raises(ValueError):
        verify_article(article("Changed"), scope)
    with pytest.raises(ValueError):
        verify_article({**a, "id": 2}, scope)


def test_weights_validated():
    result = assess(article("General information"))
    with pytest.raises(ValueError):
        score(result, {"freshness": 1})


def test_research_is_not_a_new_policy_decision():
    result = assess(article("New research shows how regulators approve rules"))
    assert result["primary_event"] == "Academic research"
    assert result["relevance_decision"] == "insufficient"


def test_rate_change_has_conditional_opposing_effects():
    result = assess(article("Central bank cuts interest rates"))
    assert {e["direction"] for e in result["effects"]} == {"positive", "negative"}
    assert result["impact"] == "uncertain"


def test_explicit_production_disruption_can_have_negative_impact():
    result = assess(article("Factory closure"))
    assert result["impact"] == "negative"
    assert result["effects"][0]["direction"] == "negative"


def test_generic_filing_does_not_establish_performance():
    a = article("8-K Item 2.02")
    a["url"] = "https://www.sec.gov/Archives/edgar/data/123/000000000000000001/index.html"
    result = assess(a)
    assert result["earnings_performance"]["performance"] == "unknown"
    assert not result["effects"]


def test_source_cannot_be_promoted_without_checks():
    assert not ready_for_pilot({"kind": "RSS", "url": "https://example.org/feed", "stage": "pilot-approved"})


def test_migration_rolls_back_on_failure(tmp_path):
    path = tmp_path / "broken.db"
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE development_assessments (id INTEGER)")
    db.execute("PRAGMA user_version=4")
    db.commit()
    with pytest.raises(sqlite3.OperationalError):
        with db:
            migrate_to_v5(db)
    assert db.execute("PRAGMA user_version").fetchone()[0] == 4
    db.close()


def test_new_database_and_backup(tmp_path):
    path = tmp_path / "new.db"
    initialize_database(path)
    db = sqlite3.connect(path)
    assert db.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    db.close()
    assert "development_assessments" in snapshot(path)
