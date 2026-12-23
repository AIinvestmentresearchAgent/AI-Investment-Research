"""Coordinate the isolated Phase 3.3C assessment without collection or writes."""
from research_system.news.v33c.evidence import passages, validate_evidence
from research_system.news.v33c.events import recognize, assess_relevance
from research_system.news.v33c.interpretation import interpret, impact
from research_system.news.v33c.dates import assess_dates
from research_system.news.v33c.scoring import score


def assess(article, as_of, weights):
    evidence = passages(article)
    dates = assess_dates(article, evidence, as_of)
    evidence += dates.pop("metadata_evidence")
    validate_evidence(article, evidence)
    events = recognize(article, [p for p in evidence if p["kind"] == "passage"])
    if dates["historical"] and not dates["continuing_evidence"]:
        for event in events:
            if event["status"] in ("reported", "proposed"):
                event["status"] = "historical"
    if dates["future_event"]:
        for event in events:
            if event["status"] == "reported":
                event["status"] = "proposed"
    relevance, explanation = assess_relevance(events)
    sectors, mechanisms = interpret(evidence, events)
    neutral = [p["id"] for p in evidence if p["kind"] == "passage"
               and "no material impact on" in p["text"].lower()
               and any(p["id"] in e["evidence"] and e["status"] == "reported" for e in events)]
    outcome = impact(mechanisms, neutral)
    scoring = score(evidence, events, sectors, mechanisms, dates, weights)
    refs = {p["id"] for p in evidence}
    for item in [*events, *mechanisms, *scoring["components"].values()]:
        if not set(item["evidence"]) <= refs:
            raise ValueError("Unresolved evidence reference")
    return {"framework": "3.3c.1", "as_of": str(as_of), "evidence": evidence,
            "events": events, "sectors": sectors, "mechanisms": mechanisms, "impact": outcome,
            "neutral_evidence": neutral, "relevance_decision": relevance,
            "relevance_explanation": explanation, "dates": dates, "scoring": scoring,
            "interpretation_confidence": "medium" if mechanisms and all(
                e["status"] == "reported" for e in events if any(r in e["evidence"] for m in mechanisms for r in m["evidence"]))
                else "low",
            "limitations": ["Source statements are reported excerpts, not independently verified.",
                            "Mechanisms are conditional and require human review.",
                            "Only a limited set of English-language patterns is supported."]}
