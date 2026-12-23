"""Interpret SEC feed metadata without inferring financial performance."""

import html
import re
from urllib.parse import urlparse

ITEMS = {
    "1.01": "Material agreement", "1.02": "Agreement termination",
    "2.01": "Acquisition or disposition", "2.02": "Results of operations",
    "2.03": "Financial obligation", "2.05": "Exit or disposal costs",
    "2.06": "Impairment", "3.01": "Listing status",
    "5.02": "Management or board change", "7.01": "Regulation FD disclosure",
    "8.01": "Other event", "9.01": "Financial statements or exhibits",
}

def performance_evidence(text):
    """Extract explicit comparative performance statements, not item codes."""
    pattern = (r"\b(?:net income|net loss|revenue|revenues|operating income|earnings per share)"
               r"\s+(?:increased|decreased|rose|fell|grew|declined)\b[^.!?]{0,100}"
               r"(?:compared (?:with|to)|versus|year.over.year|prior (?:year|quarter))[^.!?]{0,60}")
    positive, negative, statements = [], [], []
    for match in re.finditer(pattern, text, re.I):
        statement = match.group().strip()
        statements.append(statement)
        metric = statement.lower()
        rising = bool(re.search(r"\b(?:increased|rose|grew)\b", metric))
        falling = bool(re.search(r"\b(?:decreased|fell|declined)\b", metric))
        # A rising loss is adverse, while a falling loss is favorable.
        favorable = (falling if metric.startswith("net loss") else rising)
        (positive if favorable else negative).append(statement)
    direction = "mixed" if positive and negative else "positive" if positive else "negative" if negative else "unknown"
    return direction, positive, negative, statements


def parse_filing(article):
    url = urlparse(article.get("url") or "")
    if not (url.hostname == "sec.gov" or (url.hostname or "").endswith(".sec.gov")):
        return None
    match = re.search(r"/Archives/edgar/data/(\d+)/(\d{18})(?:/|$)", url.path, re.I)
    title = html.unescape(article.get("title") or "")
    summary = re.sub(r"<[^>]+>", " ", html.unescape(article.get("summary") or ""))
    form = re.search(r"\b(8-K(?:/A)?|10-Q(?:/A)?|10-K(?:/A)?|6-K(?:/A)?|20-F(?:/A)?)\b", title, re.I)
    if not match or not form:
        return None
    codes = list(dict.fromkeys(re.findall(r"\bItem\s+(\d\.\d{2})\b", title + " " + summary, re.I)))
    filed = re.search(r"\bFiled\s*:\s*(\d{4}-\d{2}-\d{2})", summary, re.I)
    period = re.search(r"\b(?:Period of report|Report period)\s*:\s*(\d{4}-\d{2}-\d{2})", summary, re.I)
    results = "2.02" in codes
    performance, positive, negative, statements = performance_evidence(summary) if results else ("unknown", [], [], [])
    return {
        "form_type": form.group(1).upper(), "cik": match.group(1),
        "accession": match.group(2), "company_name": (
            article["publisher"][:-len(" SEC Filings")] if (article.get("publisher") or "").endswith(" SEC Filings") else None),
        "filing_date": filed.group(1) if filed else None,
        "publication_date": article.get("published_at"), "report_period": period.group(1) if period else None,
        "item_codes": codes, "item_descriptions": {c: ITEMS.get(c, "Unmapped item") for c in codes},
        "earnings_assessment": {
            "results_disclosure": results, "economic_significance": "not established by item code",
            "performance": performance, "positive_evidence": positive, "negative_evidence": negative,
            "comparisons": statements,
            "missing_information": ["Financial results and comparable periods require review of the filing or exhibits."]
            if results else [],
        },
    }
