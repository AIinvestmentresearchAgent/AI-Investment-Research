"""Versioned, configurable scoring with explicit unknowns and score intervals."""

import hashlib
import json
import math
import re
import tomllib
from datetime import date, datetime

from research_system.config import PROJECT_ROOT

DIMENSIONS = ("economic_materiality", "industry_exposure", "event_significance",
              "geographic_reach", "freshness", "evidence_quality")
ECONOMIC = DIMENSIONS[:4]


def load_config(path=PROJECT_ROOT / "config" / "scoring.toml"):
    with open(path, "rb") as stream:
        config = tomllib.load(stream)
    weights = config["weights"]
    if set(weights) != set(DIMENSIONS) or any(not math.isfinite(w) or w < 0 for w in weights.values()):
        raise ValueError("Scoring weights must be finite, nonnegative and cover all dimensions.")
    if not math.isclose(sum(weights.values()), 1) or sum(weights[d] for d in ECONOMIC) <= 0:
        raise ValueError("Weights must sum to 1 and economic weights must be positive.")
    config["hash"] = hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()
    return config


def parse_date(value):
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def component(score, explanation, evidence=None):
    return {"score": score, "explanation": explanation, "evidence": evidence or []}


def date_information(article, filing, as_of):
    # Only explicit event-date statements qualify as event dates.
    text = article.get("summary") or ""
    match = re.search(r"\b(?:event date|announced on|decision date)\s*:?\s*(\d{4}-\d{2}-\d{2})", text, re.I)
    event = parse_date(match.group(1)) if match else None
    filed = parse_date((filing or {}).get("filing_date"))
    published = parse_date(article.get("published_at"))
    for value, provenance in ((event, "explicit event date"), (filed, "filing date proxy"),
                              (published, "publication date proxy")):
        if value and value <= as_of:
            return value, provenance
    return None, "unknown or future date"


def score_article(article, events, sectors, filing, as_of, config, headline_sectors=()):
    title = article.get("title") or ""
    summary = article.get("summary") or ""
    text = title + " " + summary
    categories = {e["category"] for e in events}
    components = {}
    administrative = (categories == {"Administrative or ceremonial"} and
                      any(e["location"] == "headline" for e in events) and not sectors)
    scale = re.search(r"\b(?:budget|spending|revenue|output|investment|costs?)\b[^.!?]{0,35}\b\d+(?:\.\d+)?\s+(?:million|billion|trillion)\b", text, re.I)
    broad = re.search(r"\b(?:economy.wide|nationwide)\b", text, re.I)
    if administrative:
        components["economic_materiality"] = component(0, "Headline describes a ceremonial or administrative activity without an identified economic change.")
    elif scale or broad:
        components["economic_materiality"] = component(75, "Explicit quantified measure or economy-wide scope; net effect remains unproven.", [m.group() for m in (scale, broad) if m])
    elif "Monetary policy" in categories and re.search(r"\b(?:decision|statement|rate cut|rate hike)\b", text, re.I):
        components["economic_materiality"] = component(75, "Policy decision can affect financing conditions broadly; magnitude is unknown.", ["Monetary policy"])
    elif sectors and categories & {"Government policy and regulation", "Company financial disclosure", "Industry development"}:
        components["economic_materiality"] = component(50, "A specific event has plausible exposure for a named industry or business; magnitude is unverified.", sectors)
    else:
        components["economic_materiality"] = component(None, "No reliable scale or economic magnitude established in available text.")
    if administrative:
        components["industry_exposure"] = component(0, "No business exposure identified in this narrowly defined administrative notice.")
    elif sectors:
        direct = bool(headline_sectors)
        components["industry_exposure"] = component(
            75 if direct and categories else 50 if len(sectors) > 1 or direct else 25,
            "Sector mentions indicate possible exposure, not its magnitude.", sectors)
    elif "Monetary policy" in categories or "Macroeconomic developments" in categories:
        components["industry_exposure"] = component(75, "Economy-wide event can affect multiple sectors indirectly.", sorted(categories))
    else:
        components["industry_exposure"] = component(None, "Sector exposure is not established.")
    if administrative:
        significance = component(0, "Administrative notice without an identified policy or financial decision.")
    elif "Monetary policy" in categories and re.search(r"\b(?:decision|statement|minutes|rate cut|rate hike)\b", text, re.I):
        significance = component(75, "Recognized monetary-policy event; actual surprise is unknown.", ["Monetary policy"])
    elif filing and "2.02" in filing["item_codes"]:
        significance = component(50, "Results disclosure recognized; performance and surprise are unknown.", ["SEC Item 2.02"])
    elif "Government policy and regulation" in categories and re.search(r"\b(?:proposes|adopts|rescinds|finalizes|final rule)\b", text, re.I):
        significance = component(75, "A proposal or decision is identified; implementation and scope differ.", ["Government policy and regulation"])
    elif categories & {"Government policy and regulation", "Company financial disclosure", "Company announcement"}:
        significance = component(50, "A specific policy or corporate event is identified; scale needs review.", sorted(categories))
    elif "Industry development" in categories:
        significance = component(50, "An industry development is identified; magnitude is not established.", sorted(categories))
    elif "Academic research" in categories:
        significance = component(25, "Research is identified; commercial impact remains unverified.", ["Academic research"])
    else:
        significance = component(None, "No specific economic event is established.")
    components["event_significance"] = significance
    global_match = re.search(r"\b(?:global|worldwide|international|cross.border)\b", text, re.I)
    national = re.search(r"\b(?:FOMC|Federal Reserve|nationwide|national|FDA)\b", text, re.I)
    national_rule = re.search(r"\bSEC (?:proposes|adopts|rescinds|finalizes)\b", title, re.I)
    if not national:
        national = national_rule
    regional = re.search(r"\b(?:regional|province|provincial)\b", text, re.I)
    local = re.search(r"\b(?:municipal|local government|city council)\b", text, re.I)
    if administrative:
        components["geographic_reach"] = component(0, "No economic reach is identified for this administrative notice.")
    elif global_match:
        components["geographic_reach"] = component(100, "Text explicitly indicates international scope.", [global_match.group()])
    elif national:
        components["geographic_reach"] = component(75, "Text indicates national policy or scope.", [national.group()])
    elif regional:
        components["geographic_reach"] = component(50, "Text indicates regional scope.", [regional.group()])
    elif local:
        components["geographic_reach"] = component(25, "Text indicates local scope.", [local.group()])
    else:
        components["geographic_reach"] = component(None, "Geographic scope is not established.")
    freshness_date, provenance = date_information(article, filing, as_of)
    if freshness_date:
        age = (as_of - freshness_date).days
        value = 100 if age <= 7 else 75 if age <= 30 else 50 if age <= 90 else 25 if age <= 365 else 0
        components["freshness"] = component(value, f"{age} days old using {provenance}; relevance can persist.", [freshness_date.isoformat()])
    else:
        components["freshness"] = component(None, "No usable event date or dated proxy is available.")
    from urllib.parse import urlparse
    host = (urlparse(article.get("url") or "").hostname or "").lower()
    official = any(host == domain or host.endswith("." + domain) for domain in ("sec.gov", "federalreserve.gov", "bls.gov", "fda.gov", "bea.gov"))
    if official and summary and events:
        components["evidence_quality"] = component(75, "Traceable official source with specific event text; interpretation may remain unclear.", [host])
    elif article.get("url") and summary:
        components["evidence_quality"] = component(50, "Traceable article and summary; primary evidence not confirmed.", [host])
    elif article.get("url"):
        components["evidence_quality"] = component(25, "Traceable URL but no supporting summary.", [host])
    else:
        components["evidence_quality"] = component(None, "No traceable source URL.")
    weights = config["weights"]
    def bounds(names):
        total = sum(weights[n] for n in names)
        low = sum(weights[n] * (components[n]["score"] or 0) for n in names) / total
        high = sum(weights[n] * (100 if components[n]["score"] is None else components[n]["score"]) for n in names) / total
        return round(low, 2), round(high, 2)
    emin, emax = bounds(ECONOMIC)
    low, high = bounds(DIMENSIONS)
    complete = all(components[n]["score"] is not None or weights[n] == 0 for n in DIMENSIONS)
    economic_complete = all(components[n]["score"] is not None or weights[n] == 0 for n in ECONOMIC)
    return {"components": components, "economic_relevance": emin if economic_complete else None,
            "economic_min": emin, "economic_max": emax, "research_priority_score": low if complete else None,
            "score_min": low, "score_max": high, "research_priority_display": max(1, math.ceil(low / 10)) if complete else None,
            "completeness": "complete" if complete else "incomplete",
            "event_date": freshness_date.isoformat() if freshness_date and provenance == "explicit event date" else None,
            "freshness_date": freshness_date.isoformat() if freshness_date else None, "date_provenance": provenance,
            "relevant": True if emin >= config["relevant_threshold"] else False if emax < config["relevant_threshold"] else None}
