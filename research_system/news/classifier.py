"""Conservative, evidence-based rules for news research labels."""

import re

from research_system.news.collector import plain_text
from research_system.news.sectors import SECTORS
from research_system.news.themes import THEMES

EVENT_RULES = {
    "Monetary policy": (9, ("interest rate decision", "policy rate", "monetary policy", "rate cut", "rate hike", "central bank")),
    "Macroeconomic developments": (8, ("inflation", "consumer price index", "producer price index", "PPI", "CPI", "GDP", "gross domestic product", "employment report", "unemployment", "jobs report")),
    "Government policy and regulation": (8, ("regulation", "regulations", "regulatory", "proposes rules", "finalizes rule", "policy proposal", "macroprudential policy", "subsidy", "subsidies", "tariffs", "legislation", "enforcement action", "enforcement actions", "FDA approves", "FDA grants", "FDA authorizes")),
    "Company announcements": (8, ("quarterly results", "earnings", "revenue results", "acquisition", "merger", "profit warning", "raises guidance", "cuts guidance", "reports results", "lays off", "layoffs", "job cuts", "spinout", "appoints CEO")),
    "Industry developments": (6, ("production", "generation", "supply shortage", "capacity", "offshore wind", "new factory", "clinical trial", "clinical trials", "housing purchases", "investment", "demand", "prices", "exports", "imports", "sales", "output", "fuel market", "refineries", "mall shoppers", "IPO", "follow-on offerings", "ads", "advertising", "household cleaning brand", "mining innovation")),
    "Academic research": (3, ("study finds", "study reveals", "research finds", "researchers", "research study", "research paper", "named executive director", "student leaders", "faculty")),
}


def matches(text: str, term: str) -> bool:
    return re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", text, re.IGNORECASE) is not None


def match_concepts(title: str, summary: str, concepts: tuple) -> list[dict]:
    evidence = []
    for concept in concepts:
        alternatives = concept.split("|")
        for location, text in (("headline", title), ("summary", summary)):
            term = next((word for word in alternatives if matches(text, word)), None)
            if term:
                evidence.append({"term": term, "location": location})
                break
    return evidence


def classify(title: str, summary: str = "") -> dict:
    title, summary = plain_text(title), plain_text(summary)
    sector_evidence = {name: match_concepts(title, summary, terms) for name, terms in SECTORS.items()}
    weights = {name: sum(4 if hit["location"] == "headline" else 1 for hit in hits)
               for name, hits in sector_evidence.items()}
    ranked = sorted((name for name in SECTORS if weights[name] >= 4), key=lambda name: -weights[name])
    theme_evidence = {name: match_concepts(title, summary, terms) for name, terms in THEMES.items()}
    themes = [name for name, hits in theme_evidence.items()
              if any(hit["location"] == "headline" for hit in hits) or len(hits) >= 2]
    events = {name: match_concepts(title, "", terms) for name, (_, terms) in EVENT_RULES.items()}
    # A descriptive academic headline takes precedence over incidental industry words.
    if events["Academic research"]:
        event = "Academic research"
    else:
        event = next((name for name in EVENT_RULES if events[name]), "Other")
    relevance = EVENT_RULES[event][0] if event in EVENT_RULES else 1
    if event == "Academic research" and any(matches(title, t) for t in ("study finds", "study reveals", "research finds", "research study", "research paper")):
        relevance = 5
    if event == "Company announcements" and any(matches(title, t) for t in ("earnings", "quarterly results", "profit warning", "raises guidance", "cuts guidance")):
        relevance = 9
    if event == "Academic research" and any(matches(title, t) for t in ("clinical trial", "clinical trials", "drug approval")):
        relevance = 6
    # Directional mechanisms are narrow and explicitly conditional.
    impact, positive, negative = "uncertain", [], []
    if any(matches(title, t) for t in ("FDA approves", "FDA authorizes")):
        impact = "positive"
        positive = ["An approval may enable sales for the approved product."]
        negative = ["Competing products may face additional competition."]
    elif any(matches(title, t) for t in ("plant shutdown", "production outage", "supply shortage")):
        impact = "negative"
        negative = ["Disrupted supply may reduce output or raise input costs."]
        positive = ["Alternative suppliers could gain demand."]
    elif event == "Academic research" and any(matches(title, t) for t in ("student leaders", "named executive director", "faculty")):
        impact = "neutral"
    if impact == "uncertain" and event == "Monetary policy":
        positive = ["Lower financing costs could support borrowers if rates fall."]
        negative = ["Lower rates could reduce some lenders' interest income if rates fall."]
    elif impact == "uncertain" and event in ("Government policy and regulation", "Industry developments", "Company announcements"):
        positive = ["An opportunity may arise for exposed businesses if the change improves demand or costs."]
        negative = ["Other businesses may face higher costs or competition. The feed does not establish the direction."]
    if not positive:
        positive = ["No specific positive effect is established by the available feed text."]
    if not negative:
        negative = ["No specific negative effect is established by the available feed text."]
    confidence = "high" if ranked and weights[ranked[0]] >= 4 and event != "Other" else "medium" if ranked or event != "Other" or themes else "low"
    evidence = {"sectors": {name: hits for name, hits in sector_evidence.items() if hits},
                "themes": {name: theme_evidence[name] for name in themes},
                "event": events.get(event, [])}
    explanation = {"what_happened": title, "affected_industries": ranked,
                   "potential_positive": positive, "potential_negative": negative,
                   "limitations": "Rule-based assessment from headline and feed summary. Effects depend on timing, exposure and evidence not present in the feed."}
    reason = f"{event}; sector evidence: {', '.join(ranked) or 'insufficient'}; headline event score {relevance}/10. Impact {impact} is provisional."
    return {"primary_sector": ranked[0] if ranked else None, "secondary_sectors": ranked[1:], "themes": themes,
            "impact": impact, "relevance": relevance, "classification_reason": reason, "event_type": event,
            "classification_evidence": evidence, "classification_confidence": confidence, "impact_explanation": explanation}
