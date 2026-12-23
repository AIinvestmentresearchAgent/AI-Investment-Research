from datetime import date
from research_system.news.v33c.assessment import assess
from research_system.news.v33c.run import weights


def test_conditional_mechanisms_have_resolvable_evidence():
    a={"id":1,"title":"Regulator approves drug treatment","summary":"",
       "url":"https://example.org/a","published_at":"2026-12-20"}
    r=assess(a,date(2026,12,21),weights())
    refs={p["id"] for p in r["evidence"]}
    assert r["mechanisms"]
    assert all(set(m["evidence"]) <= refs for m in r["mechanisms"])
    assert all(m["interpretation"] for m in r["mechanisms"])
