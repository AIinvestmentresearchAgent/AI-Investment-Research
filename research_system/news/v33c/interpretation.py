"""Conditional mechanisms require an event and specific supporting passages."""
import re
from research_system.news.v33c.events import tokens, phrase_hits

SECTORS = {
    "Information Technology": "software|semiconductors|semiconductor|information technology|computer hardware|cloud computing",
    "Healthcare": "healthcare|health care|drug|drugs|medicine|treatment|clinical trial|pharmaceutical|biotechnology|hospital",
    "Financials": "bank|banks|banking|lenders|insurance|financial services|asset management",
    "Industrials": "industrial|industrials|manufacturing|manufacturer|manufacturers|machinery|aircraft|rail freight",
    "Energy": "oil|gas|petroleum|refinery|refineries|energy producers|coal",
    "Utilities": "electricity|electric grid|power grid|power network|utilities|utility",
    "Materials": "steel|copper|mining|chemicals|materials producers|aluminium",
    "Consumer Staples": "food producers|food manufacturers|packaged foods|consumer staples|household staples",
    "Consumer Discretionary": "consumer discretionary|automakers|vehicle manufacturers|retailers|travel industry|luxury goods",
    "Real Estate": "real estate|property developers|housing|commercial property|reit|reits",
    "Communication Services": "telecom|telecommunications|wireless carriers|broadcasting|communication services",
}


def interpret(evidence, events):
    by_id = {p["id"]: p for p in evidence}
    sectors = {}
    for event in events:
        if event["status"] not in ("reported", "proposed"):
            continue
        for ref in event["evidence"]:
            words = tokens(by_id[ref]["text"])
            for sector, terms in SECTORS.items():
                hits = phrase_hits(words, terms)
                if hits:
                    entry = sectors.setdefault(sector, {"evidence": [], "basis": "event-linked mention"})
                    if ref not in entry["evidence"]:
                        entry["evidence"].append(ref)
    # A headline topic is not evidence of economic exposure.
    for p in evidence:
        if p.get("kind") != "passage" or p["field"] != "title":
            continue
        words = tokens(p["text"])
        for sector, terms in SECTORS.items():
            if sector not in sectors and phrase_hits(words, terms):
                sectors[sector] = {"evidence": [p["id"]], "basis": "headline topic only"}
    mechanisms = {}
    for event in events:
        if event["status"] not in ("reported", "proposed"):
            continue
        for ref in event["evidence"]:
            p = by_id[ref]
            words = tokens(p["text"])
            w = set(words)
            proposals = []
            rates = bool(phrase_hits(words, "interest rates|policy rates|policy rate|benchmark rates|interest rate|repo rate"))
            central = bool(phrase_hits(words, "central bank|federal reserve|fomc|ecb|bank of england|bank of japan|bank of canada|reserve bank|rbi"))
            if event["category"] == "Monetary policy" and rates and central:
                if w & {"cuts","cut","lowers","reduced","reduces"}:
                    proposals.extend([
                        ("rate-cut-borrowers","Real Estate","Leveraged property borrowers","positive","indirect",
                         "Lower rates may reduce refinancing costs if lenders pass them through."),
                        ("rate-cut-lenders","Financials","Lenders","negative","indirect",
                         "Lower rates may compress margins if asset yields fall faster than funding costs.")])
                if w & {"raises","raised","hikes","increases","increased"}:
                    proposals.extend([
                        ("rate-rise-borrowers","Real Estate","Leveraged property borrowers","negative","indirect",
                         "Higher rates may raise refinancing costs when existing debt matures."),
                        ("rate-rise-lenders","Financials","Lenders","positive","indirect",
                         "Higher rates may increase interest income if asset yields reprice faster than funding costs.")])
            if event["category"] in ("Corporate development","Government policy","Industry development"):
                if phrase_hits(words, "power grid|electric grid|power network|electricity transmission") and w & {"investment","spending","expansion","expands","upgrades","commits","announces","plans"}:
                    proposals.append(("grid-procurement","Industrials","Electrical equipment suppliers","positive","indirect",
                        "Network expansion may create equipment orders if funded projects proceed."))
                if phrase_hits(words, "factory|plant|production") and w & {"closure","closed","closes","shutdown","outage","suspended","suspends"}:
                    proposals.append(("production-disruption",None,"Affected plant operators","negative","direct",
                        "A shutdown may reduce output at the affected site while disruption continues."))
            if event["category"] in ("Government policy","Corporate development") and phrase_hits(words, "drug|treatment|medicine") and w & {"approved","approves","authorized","authorizes"}:
                proposals.append(("product-approval","Healthcare","Approved product producers","positive","direct",
                    "Approval may permit sales subject to launch, access and reimbursement conditions."))
            for code, sector, exposure, direction, relation, explanation in proposals:
                key = (code, sector, exposure, direction)
                if key not in mechanisms:
                    mechanisms[key] = {"rule": code, "sector": sector, "exposure": exposure,
                        "direction": direction, "relation": relation, "interpretation": explanation,
                        "evidence": [], "conditions": "Effect depends on the stated transmission conditions.",
                        "missing": ["Magnitude, firm exposure and offsets are not established."],
                        "horizon": None, "horizon_evidence": [], "confidence": "low"}
                if ref not in mechanisms[key]["evidence"]:
                    mechanisms[key]["evidence"].append(ref)
                horizon = re.search(r"\b(?:next quarter|this quarter|next year|this year|over the next \d+ years|by 20\d\d)\b", p["text"], re.I)
                if horizon:
                    mechanisms[key]["horizon"] = horizon.group()
                    mechanisms[key]["horizon_evidence"].append(ref)
    return sectors, list(mechanisms.values())


def impact(mechanisms, neutral_evidence=()):
    directions = {m["direction"] for m in mechanisms}
    if {"positive", "negative"} <= directions:
        return "Mixed"
    if directions == {"positive"}:
        return "Positive"
    if directions == {"negative"}:
        return "Negative"
    return "Neutral" if neutral_evidence else "Uncertain"
