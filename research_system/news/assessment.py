"""Coordinate the Phase 3.2 assessment without changing original article fields."""

from datetime import date

from research_system.news.classifier import match_concepts
from research_system.news.events import event_subtypes, recognize_events
from research_system.news.impact import assess_impact
from research_system.news.scoring import load_config, score_article
from research_system.news.sec_filings import parse_filing
from research_system.news.sector_evidence import TERMS
from research_system.news.themes import THEMES


def assess(article, as_of=None, config=None):
    as_of = as_of or date.today()
    config = config or load_config()
    title, summary = article.get("title") or "", article.get("summary") or ""
    filing = parse_filing(article)
    events = recognize_events(title, summary, filing)
    sector_hits = {name: match_concepts(title, summary, terms) for name, terms in TERMS.items()}
    ranks = {name: sum(4 if hit["location"] == "headline" else 1 for hit in hits)
             for name, hits in sector_hits.items()}
    sectors = sorted((name for name in ranks if ranks[name] >= 4), key=lambda name: -ranks[name])
    theme_hits = {name: match_concepts(title, summary, terms) for name, terms in THEMES.items()}
    themes = [name for name, hits in theme_hits.items()
              if any(h["location"] == "headline" for h in hits) or len(hits) >= 2]
    impact = assess_impact(title, summary, filing)
    headline_sectors = [s for s in sectors if any(h["location"] == "headline" for h in sector_hits[s])]
    scores = score_article(article, events, sectors, filing, as_of, config, headline_sectors)
    # Interpretation confidence describes the inference, independent of source authority.
    confidence = ("high" if events and sectors and impact["effects"] and
                  any(e["location"] == "headline" for e in events)
                  else "medium" if events and (sectors or filing) else "low")
    evidence = [{"category": "event", "location": e["location"], "excerpt": e["text"]} for e in events]
    for kind, hits in (("sector", sector_hits), ("theme", theme_hits)):
        for name, matches in hits.items():
            for hit in matches:
                evidence.append({"category": kind + ": " + name, "location": hit["location"], "excerpt": hit["term"]})
    return {**scores, "weights": config["weights"], "framework_version": config["version"], "config_hash": config["hash"],
            "as_of": as_of.isoformat(), "primary_sector": sectors[0] if sectors else None,
            "secondary_sectors": sectors[1:], "themes": themes, "events": events,
            "event_subtypes": event_subtypes(title, summary, filing),
            "primary_event": events[0]["category"] if events else None, "filing": filing,
            "impact": impact, "interpretation_confidence": confidence, "evidence": evidence,
            "limitations": "Rule-based interpretation of available feed text. Effects are conditional; omitted facts may change the conclusion."}
