from research_system.news.v33c.evidence import passages
from research_system.news.v33c.events import recognize, assess_relevance


def make(title, summary=""):
    return {"id":1,"title":title,"summary":summary,"url":"https://example.org/article"}


def test_contextual_event_and_incidental_mention():
    a=make("Central bank cuts interest rates","The previous report discussed inflation.")
    events=recognize(a,passages(a))
    assert any(e["category"]=="Monetary policy" for e in events)
    assert not any(e["category"]=="Economic statistics" for e in events)


def test_commercial_research_separate_from_science():
    a=make("Researchers report commercial deployment of software")
    assert assess_relevance(recognize(a,passages(a)))[0]=="potentially relevant"
    b=make("Researchers report a study")
    assert assess_relevance(recognize(b,passages(b)))[0]=="insufficient"


def test_negation_and_hypothesis_are_not_completed_events():
    a=make("Central bank has not cut interest rates")
    assert recognize(a,passages(a))[0]["status"]=="negated or disputed"
    b=make("Central bank could cut interest rates")
    assert recognize(b,passages(b))[0]["status"]=="hypothetical"
