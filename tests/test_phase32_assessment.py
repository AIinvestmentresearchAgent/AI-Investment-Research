"""Synthetic fixtures test rules only. They are not benchmark reference labels."""

from datetime import date

from research_system.news.assessment import assess
from research_system.news.impact import assess_impact
from research_system.news.scoring import date_information, load_config
from research_system.news.sec_filings import parse_filing

AS_OF = date(2026, 12, 21)


def article(title, summary="", **fields):
    return {"title": title, "summary": summary, "url": "https://example.com/news",
            "published_at": "2026-12-20", **fields}


def test_sec_item_does_not_imply_performance_or_impact():
    a = article("8-K - Current report", "<b>Filed:</b> 2026-12-19<br>Item 2.02: Results of Operations and Financial Condition",
                url="https://www.sec.gov/Archives/edgar/data/123/000000012326000001/index.htm")
    r = assess(a, AS_OF)
    assert r["filing"]["filing_date"] == "2026-12-19"
    assert r["filing"]["publication_date"] == "2026-12-20"
    assert r["filing"]["earnings_assessment"]["performance"] == "unknown"
    assert r["primary_event"] == "Company financial disclosure"
    assert r["impact"]["outcome"] == "uncertain"
    assert r["event_date"] is None
    assert r["date_provenance"] == "filing date proxy"


def test_management_change_is_not_earnings():
    a = article("8-K - Current report", "Item 5.02: Departure of Directors<br>Item 9.01: Exhibits",
                url="https://www.sec.gov/Archives/edgar/data/123/000000012326000001/index.htm")
    filing = parse_filing(a)
    assert filing["item_codes"] == ["5.02", "9.01"]
    assert not filing["earnings_assessment"]["results_disclosure"]
    assert assess(a, AS_OF)["primary_event"] == "Company announcement"


def test_sec_performance_requires_comparison():
    a = article("8-K - Current report", "Item 2.02: Results. Revenue increased 5% compared with prior year.",
                url="https://www.sec.gov/Archives/edgar/data/123/000000012326000001/index.htm")
    assert parse_filing(a)["earnings_assessment"]["performance"] == "positive"
    assert assess(a, AS_OF)["impact"]["outcome"] == "uncertain"
    assert parse_filing({**a, "url": "https://sec.gov.example.com/Archives/edgar/data/123/000000012326000001/index.htm"}) is None


def test_mixed_and_negative_effects_are_independent():
    assert assess_impact("Company cuts guidance", "")["outcome"] == "negative"
    assert assess_impact("Company raises guidance and cuts guidance", "")["outcome"] == "mixed"
    assert assess_impact("Company may cut guidance", "")["outcome"] == "uncertain"
    assert assess_impact("Market growth continues", "")["outcome"] == "uncertain"


def test_unknown_is_not_zero_and_ranges_are_explicit():
    r = assess(article("A meeting"), AS_OF)
    assert r["components"]["economic_materiality"]["score"] is None
    assert r["economic_relevance"] is None
    assert r["score_min"] < r["score_max"]
    assert r["research_priority_score"] is None
    old = assess(article("A meeting", published_at="2020-01-01"), AS_OF)
    assert old["components"]["freshness"]["score"] == 0


def test_event_dates_and_future_dates_are_not_fabricated():
    a = article("Policy update", "Event date: 2026-12-01")
    assert date_information(a, None, AS_OF) == (date(2026, 12, 1), "explicit event date")
    assert date_information(article("Future", published_at="2027-01-01"), None, AS_OF)[0] is None


def test_macro_relevance_without_sector_and_separate_confidence():
    r = assess(article("FOMC statement on interest-rate decision"), AS_OF)
    assert r["primary_sector"] is None
    assert r["primary_event"] == "Monetary policy"
    assert r["relevant"] is True
    assert r["interpretation_confidence"] == "low"
    assert r["weights"]["evidence_quality"] == .15


def test_sector_false_positive_and_word_variations():
    assert assess(article("Media lab wins student award"), AS_OF)["primary_sector"] is None
    assert assess(article("Banking rules proposed"), AS_OF)["primary_sector"] == "Financials"
    r = assess(article("Offshore wind and power grid expansion"), AS_OF)
    assert "Electrical grid expansion" in r["themes"]
    assert len([r["primary_sector"], *r["secondary_sectors"]]) >= 2


def test_config_weights_and_priority_bounds():
    config = load_config()
    assert abs(sum(config["weights"].values()) - 1) < 1e-9
    r = assess(article("SEC proposes amendments to investment adviser rules"), AS_OF, config)
    assert 0 <= r["economic_min"] <= r["economic_max"] <= 100
    assert 0 <= r["score_min"] <= r["score_max"] <= 100
    assert r["primary_event"] == "Government policy and regulation"
