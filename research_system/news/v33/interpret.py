"""Conservative evidence extraction for development research only."""
import re
from datetime import date, datetime, timezone

from research_system.news.sector_evidence import TERMS
from research_system.news.classifier import match_concepts
from research_system.news.sec_filings import parse_filing

# Action and object must occur in the same sentence. These are candidate rules,
# not proof of economic materiality or direction.
RULES = (
    ("Academic research", r"\b(?:researchers|scientists|economists|research team|researchers at|study finds|study shows|study reveals|new study|new research)\b.{0,90}\b(?:find|finds|found|shows|show|reveals|develop|developed|study|research|report|suggests|demonstrates)\b"),
    ("Academic research", r"\b(?:study|research|researchers|scientists|economists)\b.{0,45}\b(?:finds|found|shows|reveals|suggests|published|developed)\b"),
    ("Monetary policy", r"\b(?:central bank|federal reserve|ECB|bank of england|bank of japan|reserve bank of australia|bank of canada|RBI)\b.{0,65}\b(?:rate decision|interest rates?|policy rates?|monetary policy|minutes|economic projections)\b"),
    ("Economic statistics", r"\b(?:consumer price index|producer price index|CPI|PPI|GDP|employment situation|jobs report|gross domestic product|retail sales|industrial production)\b.{0,65}\b(?:release|report|estimate|rose|fell|grew|declined|increased|decreased|rises|falls|growth)\b"),
    ("Economic statistics", r"\b(?:release|report|estimate|monthly|quarterly)\b.{0,45}\b(?:consumer price index|producer price index|GDP|employment|retail sales|industrial production)\b"),
    ("Government policy", r"\b(?:government|parliament|regulator|commission|treasury|ministry|agency)\b.{0,70}\b(?:announces?|proposes?|adopts?|approves?|launches?|publishes?|finalises?|finalizes?)\b.{0,80}\b(?:funding|subsidies|rules|regulations|legislation|tax|policy|investment|tariffs)\b"),
    ("Corporate disclosure", r"\b(?:earnings|quarterly results|annual results|financial results|profit warning|financial statements)\b"),
    ("Corporate development", r"\b(?:acquires?|acquired|merges? with|agrees? to buy|announces? acquisition|raises? guidance|cuts? guidance|appoints? (?:CEO|chief executive))\b"),
    ("Industry development", r"\b(?:demand|supply|production|output|shipments|exports|sales|prices|capacity)\b.{0,45}\b(?:rose|fell|grew|declined|increased|decreased|expanded|contracted|rises|falls|growth|shortage|surge)\b"),
    ("Industry development", r"\b(?:rising|falling|growing|declining|expanding|reduced)\b.{0,35}\b(?:demand|supply|production|output|shipments|sales|prices|capacity)\b"),
    ("Monetary policy", r"\b(?:FOMC|Federal Open Market Committee)\b.{0,55}\b(?:minutes|statement|projections|decision)\b"),
    ("Economic statistics", r"\b(?:consumer price index|producer price index|employment situation|GDP estimates|gross domestic product)\b.{0,45}\b(?:release|report|estimate|rose|fell|grew|declined)\b"),
    ("Government policy", r"\b(?:FDA|regulator|agency)\b.{0,35}\b(?:approves?|approved|authorizes?|authorized|rejects?|rejected)\b.{0,60}\b(?:drug|treatment|medicine|application)\b"),
    ("Industry development", r"\b(?:plant|factory|production)\b.{0,45}\b(?:shutdown|closure|outage)\b"),
    ("Academic research", r"\b(?:clinical trial|clinical trials|research study)\b.{0,55}\b(?:results|finds|found|published)\b"),
    ("Monetary policy", r"\b(?:central bank|federal reserve|bank of \w+|reserve bank|ECB|RBI)\b.{0,70}\b(?:holds?|cuts?|raises?|keeps?|decides?)\b.{0,50}\b(?:rates?|policy|repo)\b"),
    ("Economic statistics", r"\b(?:inflation|GDP|employment|industrial production|retail sales|producer prices|consumer prices)\b.{0,50}\b(?:rose|fell|grew|declined|increased|decreased|report|released|statistics)\b"),
    ("Government policy", r"\b(?:issues?|issued|adopts?|adopted|approves?|approved|finalises?|finalizes?|enacts?|enacted|proposes?|proposed)\b.{0,80}\b(?:rules|regulations|legislation|policy|amendments|guidance|funding|licen[cs]e)\b"),
    ("Corporate disclosure", r"\b(?:reports?|reported|announces?|released)\b.{0,50}\b(?:earnings|quarterly results|financial results|revenue)\b"),
    ("Corporate development", r"\b(?:announces?|plans?|commits?|approved|approves?|opens?|opened|expands?|expanded)\b.{0,70}\b(?:factory|plant|capacity|investment|grid|facility|acquisition)\b"),
    ("Industry development", r"\b(?:production|output|supply|demand|exports|sales)\b.{0,45}\b(?:rose|fell|increased|decreased|declined|expanded|shortage)\b"),
    ("Administrative", r"\b(?:handbook of definitions|statistical work programme|business appointment rules advice|challenge winners|seeks candidates for membership)\b"),
    ("Reference material", r"\b(?:guidance:|database:|access the .* database|sets out the technical detail)"),
)
NON_EVENTS = {"Administrative", "Reference material"}


def statements(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|[\r\n]+", text or "") if s.strip()]


def extract(article):
    evidence = []
    for location in ("title", "summary"):
        for statement in statements(article.get(location)):
            for category, pattern in RULES:
                match = re.search(pattern, statement, re.I)
                if match:
                    # A limited guard. Negation scope and quotations still need review.
                    context = statement[max(0, match.start()-25):match.end()]
                    status = "uncertain" if re.search(r"\b(?:not|might|rumou?red|denied|could)\b", context, re.I) else "reported"
                    evidence.append({"category": category, "location": location,
                                     "passage": statement, "matched": match.group(),
                                     "status": status, "url": article["url"]})
    return evidence


def dates(article, filing, as_of):
    def parse(value):
        try:
            return date.fromisoformat(str(value)[:10]) if value else None
        except ValueError:
            return None
    publication = parse(article.get("published_at"))
    filed = parse((filing or {}).get("filing_date"))
    match = re.search(r"\b(?:event date|decision date|announced on)\s*:?\s*(\d{4}-\d\d-\d\d)", article.get("summary") or "", re.I)
    event = parse(match.group(1)) if match else None
    chosen = next(((d, p) for d, p in ((event, "event"), (filed, "filing proxy"), (publication, "publication proxy")) if d and d <= as_of), (None, "unknown"))
    day, provenance = chosen
    age = (as_of-day).days if day else None
    freshness = None if age is None else 100 if age <= 7 else 75 if age <= 30 else 50 if age <= 90 else 25 if age <= 365 else 0
    return {"publication": str(publication) if publication else None, "filing": str(filed) if filed else None,
            "event": str(event) if event else None, "freshness_date": str(day) if day else None,
            "provenance": provenance, "age_days": age, "future_publication": bool(publication and publication > as_of),
            "freshness": freshness}


def assess(article, as_of=None, weights=None):
    as_of = as_of or datetime.now(timezone.utc).date()
    filing = parse_filing(article)
    evidence = extract(article)
    if filing and "2.02" in filing["item_codes"]:
        evidence.insert(0, {"category": "Corporate disclosure", "location": "filing metadata",
                            "passage": "SEC Item 2.02", "status": "reported", "url": article["url"]})
    elif filing and "5.02" in filing["item_codes"]:
        evidence.insert(0, {"category": "Corporate development", "location": "filing metadata",
                            "passage": "SEC Item 5.02", "status": "reported", "url": article["url"]})
    reported = [e for e in evidence if e["status"] == "reported"]
    substantive = [e for e in reported if e["category"] not in NON_EVENTS | {"Academic research"}]
    headline = [e for e in reported if e["location"] == "title"]
    academic_headline = any(e["category"] == "Academic research" for e in headline)
    admin_headline = any(e["category"] in NON_EVENTS for e in headline)
    if academic_headline or admin_headline:
        # A study about a policy is not itself a new policy decision.
        substantive = [e for e in substantive if e["location"] == "filing metadata"]
    decision = "relevant" if substantive else "not relevant" if admin_headline or (reported and all(e["category"] in NON_EVENTS for e in reported)) else "insufficient"
    title, summary = article.get("title") or "", article.get("summary") or ""
    sectors = {}
    for name, terms in TERMS.items():
        hits = match_concepts(title, summary, terms)
        direct = [h for h in hits if h["location"] == "headline"]
        linked = [e for e in substantive if match_concepts("", e["passage"], terms)]
        if direct or (substantive and linked):
            sectors[name] = {"basis": "headline" if direct else "event statement", "evidence": direct or linked}
    theme_terms = {
        "AI infrastructure": ("AI infrastructure", "data centers", "data centres"),
        "Grid expansion": ("grid expansion", "grid investment", "power network"),
        "Electrification": ("electrification", "electric vehicles"),
        "Healthcare innovation": ("clinical trials", "clinical trial", "drug approval"),
        "Infrastructure investment": ("infrastructure investment",),
        "Defense spending": ("defense spending", "defence spending"),
        "Demographics": ("population ageing", "population aging", "demographic change"),
    }
    themes = {name: hits for name, terms in theme_terms.items()
              if (hits := match_concepts(title, summary, terms))
              and any(h["location"] == "headline" for h in hits)}
    effects = []
    # Conditional mechanisms require a matching event passage, not a sector mention.
    mechanisms = (
        (r"\b(?:cuts?|cut|lowers?|reduced?|reduces?)\b.{0,35}\b(?:interest rates?|policy rates?|benchmark rates?)\b",
         "Real Estate", "positive", "Leveraged property borrowers", "Lower rates may reduce refinancing costs if lenders pass them through."),
        (r"\b(?:cuts?|cut|lowers?|reduced?|reduces?)\b.{0,35}\b(?:interest rates?|policy rates?|benchmark rates?)\b",
         "Financials", "negative", "Lenders", "Lower rates may compress lending margins if funding costs do not fall as much."),
        (r"\b(?:raises?|raised|hikes?|increases?)\b.{0,35}\b(?:interest rates?|policy rates?|benchmark rates?)\b",
         "Real Estate", "negative", "Leveraged property borrowers", "Higher rates may raise refinancing costs as debt matures."),
        (r"\b(?:grid|electricity|power network)\b.{0,65}\b(?:investment|spending|upgrades?|expansion)\b",
         "Industrials", "positive", "Equipment suppliers", "Network work may create equipment demand if procurement proceeds."),
        (r"\b(?:plant|factory|production)\b.{0,45}\b(?:shutdown|closure|outage)\b",
         "Industrials", "negative", "Affected manufacturers", "Interrupted production may reduce output at the affected site."),
        (r"\b(?:FDA|regulator)\b.{0,35}\b(?:approves?|approved|authorizes?)\b.{0,60}\b(?:drug|treatment|medicine)\b",
         "Healthcare", "positive", "Approved product producers", "Approval may permit sales subject to remaining conditions."),
    )
    for item in substantive:
        for pattern, sector, direction, exposure, mechanism in mechanisms:
            if re.search(pattern, item["passage"], re.I):
                horizon = re.search(r"\b(?:this year|next year|next quarter|this quarter|over the next \d+ years|by 20\d\d)\b", item["passage"], re.I)
                effect = {"sector": sector, "exposure": exposure, "direction": direction, "interpretation": mechanism,
                          "horizon": horizon.group() if horizon else None, "fact": item["passage"], "url": item["url"],
                          "limitations": "Scale, timing and offsets require further evidence."}
                if effect not in effects:
                    effects.append(effect)
    directions = {e["direction"] for e in effects}
    impact = next(iter(directions)) if len(directions) == 1 else "neutral" if decision == "not relevant" else "uncertain"
    headline_sectors = [name for name, info in sectors.items() if info["basis"] == "headline"]
    result = {"framework": "3.3b.1", "as_of": str(as_of), "relevance_decision": decision,
              "primary_event": (headline or substantive or reported or [{}])[0].get("category"),
              "facts": reported, "fact_status": "Source-reported excerpts, not independently verified.",
              "unconfirmed": [e for e in evidence if e not in reported],
              "sector_candidates": sectors, "primary_sector": headline_sectors[0] if len(headline_sectors) == 1 else None,
              "themes": themes, "effects": effects, "dates": dates(article, filing, as_of),
              "earnings_performance": filing["earnings_assessment"] if filing and "2.02" in filing["item_codes"] else None,
              "impact": impact, "filing": filing,
              "interpretation_confidence": "medium" if substantive and effects else "low",
              "unknowns": ["Independent corroboration, affected firms, magnitude and timing are not established by this assessment."],
              "limitations": ["Feed text may omit magnitude, scope, timing and offsets.",
                              "Rule matches are provisional and require independent review."]}
    from research_system.news.v33.scoring import score
    result["scoring"] = score(result, weights)
    return result
