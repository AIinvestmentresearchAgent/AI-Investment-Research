from datetime import date
from research_system.news.v33c.assessment import assess
from research_system.news.v33c.run import weights
from research_system.news.v33c.interpretation import impact


def test_opposing_effects_are_mixed_and_deduplicated():
    a={"id":1,"title":"Central bank cuts interest rates",
       "summary":"Central bank cuts interest rates.","url":"https://example.org/a"}
    r=assess(a,date(2026,12,21),weights())
    assert r["impact"]=="Mixed"
    assert len(r["mechanisms"])==2
    assert all(len(m["evidence"])==2 for m in r["mechanisms"])


def test_unknown_does_not_become_mixed_or_neutral():
    assert impact([])=="Uncertain"
    assert impact([],["explicit"])=="Neutral"
    assert impact([{"direction":"negative"}])=="Negative"


def test_negative_and_neutral_require_explicit_evidence():
    a={"id":1,"title":"Factory closure","summary":"","url":"https://example.org/a"}
    assert assess(a,date(2026,12,21),weights())["impact"]=="Negative"
    a["title"]="Government announces no material impact on policy"
    r=assess(a,date(2026,12,21),weights())
    assert r["impact"]=="Neutral" and r["neutral_evidence"]
