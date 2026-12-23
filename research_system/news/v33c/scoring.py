"""Traceable provisional scoring. Each known value has a rule and source references."""
from research_system.news.v33c.events import tokens, phrase_hits


def score(evidence, events, sectors, mechanisms, dates, weights):
    expected = {"economic_materiality": .25, "industry_exposure": .20, "event_significance": .20,
                "geographic_reach": .10, "freshness": .10, "evidence_quality": .15}
    if weights != expected:
        raise ValueError("Phase 3.3C requires the six approved weights")
    by_id = {p["id"]: p for p in evidence}
    usable = [e for e in events if e["status"] in ("reported", "proposed")
              and e["category"] not in ("Administrative", "Corporate filing")
              and (e["category"] != "Academic research" or e.get("commercial_evidence"))]
    refs = list(dict.fromkeys(r for e in usable for r in e["evidence"]))
    def component(value, rule, supporting, reason, missing):
        return {"score": value, "rule": rule, "evidence": list(dict.fromkeys(supporting)),
                "explanation": reason, "missing": missing}
    def unknown(rule, reason):
        return component(None, rule, [], reason, ["Required evidence is unavailable."])
    components = {}
    # Quantification alone does not establish large economic materiality.
    material = []
    for ref in refs:
        words = tokens(by_id[ref]["text"])
        if (phrase_hits(words, "revenue|output|investment|spending|sales|inflation|production")
            and any(w.isdigit() for w in words)
            and phrase_hits(words, "compared with|compared to|versus|year on year|prior year|previous year")):
            material.append(ref)
    components["economic_materiality"] = (
        component(50, "materiality.comparison", material,
            "A quantified economic measure has a stated comparison. Relative importance is unverified.",
            ["Broader economic scale and offsets are unknown."]) if material else
        unknown("materiality.unknown", "No quantified comparative measure establishes materiality."))
    linked = list(dict.fromkeys(r for m in mechanisms for r in m["evidence"]))
    components["industry_exposure"] = (
        component(50, "exposure.mechanism", linked,
            "A documented conditional mechanism identifies a business exposure.",
            ["Exposure size is unverified."]) if linked else
        unknown("exposure.unknown", "An industry mention alone does not establish exposure."))
    reported = [r for e in usable if e["status"] == "reported" for r in e["evidence"]]
    proposed = [r for e in usable if e["status"] == "proposed" for r in e["evidence"]]
    if reported:
        components["event_significance"] = component(50, "significance.reported", reported,
            "A specific development is reported. Economic scale remains uncertain.", ["Actual surprise and scale."])
    elif proposed:
        components["event_significance"] = component(25, "significance.proposed", proposed,
            "A proposal is identified, with implementation uncertain.", ["Final decision and timing."])
    else:
        components["event_significance"] = unknown("significance.unknown", "No supported economic event.")
    geo = []
    for ref in refs:
        words = tokens(by_id[ref]["text"])
        for level, terms in ((100,"worldwide|across the globe|global rollout"),
                             (75,"nationwide|across the country"),(50,"across the region|regional rollout"),
                             (25,"citywide|municipal|local rollout")):
            if phrase_hits(words, terms):
                geo.append((level, ref))
                break
    components["geographic_reach"] = (
        component(max(v for v,r in geo), "geography.explicit_scope", [r for v,r in geo],
            "The event passage explicitly describes geographic scope.", ["Realized reach may differ."]) if geo else
        unknown("geography.unknown", "Publisher location does not establish event reach."))
    date_refs = dates["basis_evidence"]
    components["freshness"] = (
        component(dates["score"], "freshness." + dates["basis"], date_refs,
            "Age bands use the stated event date or a labelled date proxy.",
            [] if dates["basis"] == "event" else ["Actual event date is unknown."])
        if dates["score"] is not None and date_refs else
        unknown("freshness.unknown", "No reliable date or date proxy."))
    source = [p["id"] for p in evidence if p["kind"] == "passage"]
    from urllib.parse import urlparse
    host = (urlparse(evidence[0]["url"]).hostname or "").lower() if evidence else ""
    official = any(host == h or host.endswith("." + h) for h in
                   ("sec.gov","federalreserve.gov","bls.gov","fda.gov","ecb.europa.eu"))
    if source:
        components["evidence_quality"] = component(75 if official else 50,
            "evidence.official_domain" if official else "evidence.traceable",
            source[:1], "A source passage is traceable" + (" to a recognized official domain." if official else "."),
            ["Independent corroboration and interpretation remain unverified."])
    else:
        components["evidence_quality"] = unknown("evidence.unknown", "No source passage is available.")
    for name, c in components.items():
        c["weight"] = weights[name]
    economic = ("economic_materiality","industry_exposure","event_significance","geographic_reach")
    def bounds(names):
        weight = sum(weights[n] for n in names)
        lo = sum(weights[n] * (components[n]["score"] if components[n]["score"] is not None else 0) for n in names)/weight
        hi = sum(weights[n] * (components[n]["score"] if components[n]["score"] is not None else 100) for n in names)/weight
        complete = all(components[n]["score"] is not None for n in names)
        return {"min": round(lo,2), "max": round(hi,2), "value": round(lo,2) if complete else None}
    return {"components": components, "economic_relevance": bounds(economic),
            "research_priority": bounds(tuple(weights)), "complete": all(c["score"] is not None for c in components.values())}
