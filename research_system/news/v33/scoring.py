"""Documented provisional scoring. Unknown dimensions contribute ranges, not zeros."""
WEIGHTS = {"economic_materiality": .25, "industry_exposure": .20, "event_significance": .20,
           "geographic_reach": .10, "freshness": .10, "evidence_quality": .15}
ECONOMIC = ("economic_materiality", "industry_exposure", "event_significance", "geographic_reach")


def score(result, weights=None):
    weights = weights or WEIGHTS
    if set(weights) != set(WEIGHTS) or any(w < 0 for w in weights.values()) or abs(sum(weights.values())-1) > 1e-8:
        raise ValueError("Weights must cover all dimensions and sum to one")
    facts = result["facts"]
    substantive = [f for f in facts if f["category"] not in ("Administrative", "Reference material", "Academic research")]
    administrative = result["relevance_decision"] == "not relevant"
    import re
    passages = " ".join(f["passage"] for f in substantive)
    quantified = bool(re.search(r"\b(?:revenue|output|production|investment|spending|inflation|rates?|sales|demand)\b.{0,45}(?:[$€£¥]\s?\d|\b\d+(?:\.\d+)?\s?(?:percent|%|billion|million|basis points)).{0,55}\b(?:compared with|compared to|versus|year.over.year|previous year|prior year)\b", passages, re.I))
    scope = bool(re.search(r"\b(?:nationwide|national|countrywide|across the country|nationally)\b", passages, re.I))
    international = bool(re.search(r"\b(?:global|worldwide|cross-border|multinational)\b", passages, re.I))
    decision = bool(re.search(r"\b(?:adopted|enacted|approved|cuts?|raises?|holds?|rejected|shutdown|closure|profit warning)\b", passages, re.I))
    # Scores reflect the level of documented evidence, not actual forecast returns.
    dimensions = {
      "economic_materiality": (0, "Explicitly administrative or reference material.") if administrative else
        (50, "A quantified economic measure and comparison are reported. Relative materiality still requires review.") if quantified else
        (None, "Magnitude relative to a comparison is not established."),
      "industry_exposure": (0, "No economic event identified in administrative material.") if administrative else
        (50, "A conditional mechanism identifies an exposed industry; its size remains unknown.") if substantive and result["effects"] else
        (None, "Affected industry exposure is not established."),
      "event_significance": (0, "Explicit administrative or reference material.") if administrative else
        (75, "A concrete decision or disruption is reported. Its wider significance remains provisional.") if decision else
        (50, "A specific development is reported without established significance.") if substantive else
        (None, "No specific event established."),
      "geographic_reach": (100, "The passage explicitly describes global reach.") if international else
        (75, "The passage explicitly describes national reach.") if scope else
        (None, "Geographic reach is not established."),
      "freshness": (result["dates"]["freshness"], "Age uses the documented event date or explicitly marked date proxy."),
      "evidence_quality": (75, "Source URL and specific event passage are available; authority and accuracy require review.") if substantive and any(f.get("location") == "title" for f in substantive) else
        (50, "A source-linked passage is available without independent corroboration.") if facts else
        (None, "No specific supporting passage matched.")
    }
    components = {k: {"score": v[0], "reason": v[1], "weight": weights[k]} for k,v in dimensions.items()}
    def bounds(keys):
        total = sum(weights[k] for k in keys)
        if not total:
            return {"min": None, "max": None, "value": None}
        low = sum(weights[k] * (dimensions[k][0] if dimensions[k][0] is not None else 0) for k in keys) / total
        high = sum(weights[k] * (dimensions[k][0] if dimensions[k][0] is not None else 100) for k in keys) / total
        return {"min": round(low, 2), "max": round(high, 2), "value": round(low, 2) if abs(low-high)<1e-8 else None}
    return {"components": components, "economic_relevance": bounds(ECONOMIC),
            "research_priority": bounds(tuple(WEIGHTS)),
            "complete": all(dimensions[k][0] is not None for k in WEIGHTS if weights[k] > 0),
            "note": "Ranges use 0–100 for unknown components. Interpretation confidence is separate."}
