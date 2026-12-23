from datetime import date
from research_system.news.v33c.dates import assess_dates
from research_system.news.v33c.evidence import passages


def test_future_event_not_scored_as_current():
    a={"id":1,"title":"Event date: 2027-01-01","summary":"","url":"https://example.org/a",
       "published_at":"2026-12-20"}
    d=assess_dates(a,passages(a),date(2026,12,21))
    assert d["future_event"] and d["score"] is None


def test_old_publication_proxy_and_conflict():
    a={"id":1,"title":"Event date: 2020-01-01","summary":"Event date: 2021-01-01",
       "url":"https://example.org/a","published_at":"2026-12-20"}
    assert assess_dates(a,passages(a),date(2026,12,21))["conflicts"]==["event"]
    a.update(title="Historical report",summary="",published_at="2020-01-01")
    d=assess_dates(a,passages(a),date(2026,12,21))
    assert d["historical"] and d["score"]==0 and d["basis"]=="publication proxy"


def test_html_filing_date_keeps_original_evidence():
    a={"id":1,"title":"Filing","summary":"<b>Filed:</b> 2026-12-14<br>Item 5.02",
       "url":"https://example.org/a","published_at":None}
    p=passages(a)
    d=assess_dates(a,p,date(2026,12,21))
    assert d["filing"]=="2026-12-14" and d["basis"]=="filing proxy"
    assert any("<b>Filed:</b>" in x["text"] for x in p if x["id"] in d["basis_evidence"])
