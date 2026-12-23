"""Conservative event recognition with traceable text matches."""

import re

RULES = (
    ("Monetary policy", r"\b(?:FOMC|federal open market committee|interest.rate (?:decision|cut|hike)|policy rate|monetary policy|central bank)\b"),
    ("Macroeconomic developments", r"\b(?:PPI|CPI|GDP|inflation report|employment report|jobs report|gross domestic product|producer price index|consumer price index|economic projections|payrolls|unemployment rate)\b"),
    ("Government policy and regulation", r"\b(?:regulatory proposal|proposed rule|final rule|regulation|regulations|legislation|tariffs|subsidies|FDA (?:approves|approved|authorizes|grants|rejects)|drug approval|(?:SEC|Federal Reserve|CFTC) (?:proposes|rescinds|adopts|finalizes|charges|issues enforcement action)|(?:proposes|adopts|rescinds) (?:amendments|rules)|enforcement action)\b"),
    ("Company financial disclosure", r"\b(?:earnings|quarterly results|financial results|profit warning|revenue results|raises guidance|cuts guidance)\b"),
    ("Company announcement", r"\b(?:acquisition|merger|appoints CEO|management change|layoffs|job cuts|plant closure|spinout|appoints chief executive)\b"),
    ("Industry development", r"\b(?:production outage|supply shortage|factory opening|capacity expansion|offshore wind|housing purchases|home sales|industrial production|oil production|(?:oil|diesel|fuel|gas) (?:exports|imports|shipments)|(?:oil|diesel|fuel|gas) flows)\b"),
    ("Academic research", r"\b(?:study finds|study reveals|research finds|research paper|clinical trial|clinical trials)\b"),
    ("Administrative or ceremonial", r"\b(?:challenge winners|student awards|seeks candidates for membership|announces .*? meeting date)\b"),
)

SUBTYPES = (
    ("FOMC minutes", r"\b(?:FOMC|federal open market committee)\b.{0,35}\bminutes\b|\bminutes\b.{0,35}\bFOMC\b"),
    ("FOMC statement", r"\b(?:FOMC|federal open market committee)\b.{0,35}\bstatement\b"),
    ("Interest-rate decision", r"\b(?:interest.rate decision|rate decision|rate hike|rate cut|policy rate decision)\b"),
    ("Economic projections", r"\beconomic projections\b"),
    ("Inflation report", r"\b(?:CPI|consumer price index|inflation report)\b"),
    ("Producer prices", r"\b(?:PPI|producer price index)\b"),
    ("Employment report", r"\b(?:employment report|jobs report|payrolls|unemployment rate)\b"),
    ("Regulatory proposal", r"\b(?:regulatory proposal|proposed rule)\b"),
    ("Regulatory proposal", r"\b(?:SEC|Federal Reserve|CFTC) proposes (?:amendments|rules)\b"),
    ("Regulatory decision", r"\b(?:final rule|FDA (?:approves|approved|authorizes|rejects))\b"),
    ("Earnings disclosure", r"\b(?:earnings|quarterly results|financial results)\b"),
)


def event_subtypes(title, summary, filing):
    matches = []
    if filing and "2.02" in filing["item_codes"]:
        matches.append({"subtype": "Earnings disclosure", "location": "SEC item", "text": "2.02"})
    for name, pattern in SUBTYPES:
        for location, text in (("headline", title), ("summary", summary)):
            match = re.search(pattern, text or "", re.I)
            if match:
                matches.append({"subtype": name, "location": location, "text": match.group()})
                break
    return matches


def recognize_events(title, summary, filing=None):
    found = []
    if filing:
        codes = filing["item_codes"]
        if "2.02" in codes:
            found.append({"category": "Company financial disclosure", "location": "SEC item", "text": "2.02"})
        if "5.02" in codes or "2.01" in codes:
            code = "5.02" if "5.02" in codes else "2.01"
            found.append({"category": "Company announcement", "location": "SEC item", "text": code})
    for category, pattern in RULES:
        if any(e["category"] == category for e in found):
            continue
        for location, text in (("headline", title), ("summary", summary)):
            match = re.search(pattern, text or "", re.I)
            if match:
                found.append({"category": category, "location": location, "text": match.group()})
                break
    # Prefer headline evidence over incidental summary mentions.
    found.sort(key=lambda e: {"SEC item": 0, "headline": 1, "summary": 2}[e["location"]])
    return found
