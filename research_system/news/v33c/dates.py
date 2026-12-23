"""Date provenance includes references to article metadata or source passages."""
from datetime import date
import re
import hashlib
from research_system.news.v33c.evidence import plain


def parse_date(value):
    try:
        return date.fromisoformat(str(value)[:10]) if value else None
    except ValueError:
        return None


def assess_dates(article, evidence, as_of):
    published = parse_date(article.get("published_at"))
    collected = parse_date(article.get("retrieved_at"))
    explicit = {}
    for p in evidence:
        for label, pattern in (("event", r"\b(?:event date|decision date|announced on)\s*:?\s*(\d{4}-\d\d-\d\d)"),
                               ("filing", r"\bfiled\s*:\s*(\d{4}-\d\d-\d\d)"),
                               ("effective", r"\beffective(?: date| on)?\s*:?\s*(\d{4}-\d\d-\d\d)")):
            match = re.search(pattern, plain(p["text"]), re.I)
            d = parse_date(match.group(1)) if match else None
            if d:
                explicit.setdefault(label, []).append({"date": str(d), "evidence": p["id"]})
    conflicts = [k for k,v in explicit.items() if len({x["date"] for x in v}) > 1]
    event = parse_date(explicit.get("event", [{}])[0].get("date"))
    filed = parse_date(explicit.get("filing", [{}])[0].get("date"))
    effective = parse_date(explicit.get("effective", [{}])[0].get("date"))
    future = bool(event and event > as_of)
    chosen, basis, refs = None, "unknown", []
    metadata = []
    if published:
        ref = hashlib.sha256(f"{article['id']}|published_at|{article['published_at']}".encode()).hexdigest()[:24]
        metadata.append({"id": ref, "kind": "metadata", "field": "published_at", "text": article["published_at"],
                         "url": article["url"], "start": None, "end": None})
    if not conflicts and not future and not (published and published > as_of):
        for d, b in ((event,"event"),(filed,"filing proxy"),(published,"publication proxy")):
            if d and d <= as_of:
                chosen, basis = d, b
                refs = ([x["evidence"] for x in explicit.get("event" if b == "event" else "filing", [])]
                        if b != "publication proxy" else [metadata[0]["id"]])
                break
    age = (as_of-chosen).days if chosen else None
    continuing_refs = [p["id"] for p in evidence if any(
        term in p["text"].lower() for term in ("remains in force", "continues to apply", "still in effect"))]
    fresh = None if age is None else 100 if age <= 7 else 75 if age <= 30 else 50 if age <= 90 else 25 if age <= 365 else 0
    return {"publication": str(published) if published else None, "collection": str(collected) if collected else None,
            "filing": str(filed) if filed else None, "event": str(event) if event else None,
            "effective": str(effective) if effective else None, "explicit_evidence": explicit,
            "conflicts": conflicts, "future_event": future, "future_publication": bool(published and published > as_of),
            "historical": age is not None and age > 365,
            "continuing": "source reported" if continuing_refs else "not established",
            "continuing_evidence": continuing_refs,
            "freshness_date": str(chosen) if chosen else None, "basis": basis, "basis_evidence": refs,
            "metadata_evidence": metadata, "score": fresh}
