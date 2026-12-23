"""Keep directional mechanisms independent from event recognition."""

import re

# Narrow statements of observed developments. These describe conditional effects.
EFFECT_RULES = (
    (r"\bFDA (?:approves|approved|authorizes)\b", "positive", "Approval may enable sales of the approved product."),
    (r"\bFDA (?:rejects|rejected)\b", "negative", "Rejection may delay sales of the affected product."),
    (r"\b(?:plant closure|plant shutdown|production outage)\b", "negative", "A shutdown may reduce output at the affected facility."),
    (r"\b(?:supply shortage|shortage of supply)\b", "negative", "A shortage may raise costs for affected buyers."),
    (r"\b(?:cuts guidance|profit warning|lowered guidance)\b", "negative", "Lower guidance may indicate weaker expected performance."),
    (r"\b(?:raises guidance|raised guidance)\b", "positive", "Higher guidance may indicate stronger expected performance."),
)


def assess_impact(title, summary, filing=None):
    effects = []
    for pattern, direction, mechanism in EFFECT_RULES:
        for location, text in (("headline", title), ("summary", summary)):
            match = re.search(pattern, text or "", re.I)
            if match:
                prefix = (text or "")[max(0, match.start()-45):match.start()]
                if re.search(r"\b(?:not|no|may|might|could|if|denied|denies|rumor of)\b[^.!?;]*$", prefix, re.I):
                    continue
                effects.append({"direction": direction, "mechanism": mechanism, "location": location,
                                "evidence": match.group(), "horizon": None,
                                "limitations": "Effect is conditional and limited to the affected exposure."})
                break
    directions = {effect["direction"] for effect in effects}
    outcome = ("mixed" if len(directions) > 1 else next(iter(directions)) if directions else "uncertain")
    if not effects and re.search(r"\b(?:annual meeting date|challenge winners|student awards|seeks candidates for membership)\b", title or "", re.I):
        outcome = "neutral"
    limitation = ("A filing item identifies the disclosure, not financial performance."
                  if filing and "2.02" in filing["item_codes"] else
                  "Available text may omit scale, expectations, offsets and affected parties.")
    return {"outcome": outcome, "effects": effects, "limitations": limitation}
