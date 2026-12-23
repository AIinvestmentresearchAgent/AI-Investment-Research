import pytest
from datetime import date
from research_system.news.v33c.assessment import assess
from research_system.news.v33c.run import weights


def test_unknown_components_and_bounds():
    a={"id":1,"title":"General information","summary":"","url":"https://example.org/a"}
    r=assess(a,date(2026,12,21),weights())
    c=r["scoring"]["components"]["economic_materiality"]
    assert c["score"] is None and c["missing"] and c["rule"]
    assert r["scoring"]["research_priority"]["min"] < r["scoring"]["research_priority"]["max"]
    assert not r["scoring"]["complete"]


def test_weights_cannot_change():
    a={"id":1,"title":"General information","summary":"","url":"https://example.org/a"}
    w=weights()
    w["freshness"]=0
    with pytest.raises(ValueError):
        assess(a,date(2026,12,21),w)
