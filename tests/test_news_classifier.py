from research_system.news.classifier import classify
from research_system.news.sectors import SECTORS


def test_sector_and_theme_classification():
    result = classify("Power grid expansion", "Electricity investment")
    assert result["primary_sector"] == "Utilities"
    assert "Electrical grid expansion" in result["themes"]
    assert result["impact"] == "uncertain"
    assert 1 <= result["relevance"] <= 10
    assert len(SECTORS) == 11


def test_unknown_text_remains_unclassified():
    result = classify("An announcement")
    assert result["primary_sector"] is None
    assert result["impact"] == "uncertain"


def test_word_variations_and_independent_macro_relevance():
    assert classify("Banking regulations announced")["primary_sector"] == "Financials"
    assert classify("Offshore wind capacity expands")["primary_sector"] == "Energy"
    assert classify("Clinical trials begin")["primary_sector"] == "Healthcare"
    assert classify("Housing purchases rise")["primary_sector"] == "Real Estate"
    macro = classify("PPI rises in November")
    assert macro["primary_sector"] is None
    assert macro["relevance"] >= 8


def test_incidental_summary_and_ambiguous_terms_do_not_dominate():
    result = classify("Building blocks from seaweed", "MIT Media Lab researchers discuss agriculture.")
    assert result["primary_sector"] is None
    assert not classify("Economics department appoints head", "A researcher studies artificial intelligence.")["themes"]


def test_multiple_sectors_and_independent_themes():
    result = classify("Banking and offshore wind investment")
    assert {result["primary_sector"], *result["secondary_sectors"]} == {"Financials", "Energy"}
    policy = classify("Government subsidies announced")
    assert policy["primary_sector"] is None
    assert "Government subsidies and regulations" in policy["themes"]


def test_growth_does_not_imply_positive_impact():
    result = classify("Electricity generation doubled from 2000 to 2025")
    assert result["impact"] == "uncertain"
    assert result["classification_evidence"]["sectors"]
    assert result["impact_explanation"]["limitations"]


def test_earnings_rank_above_academic_appointment():
    assert classify("Company reports quarterly results")["relevance"] == 9
    assert classify("Professor named executive director")["relevance"] == 3
