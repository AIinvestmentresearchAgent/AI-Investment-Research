"""Contextual event candidates from clause-level action and object evidence."""
import re
from urllib.parse import urlparse
from research_system.news.v33c.evidence import passages, plain

# Explicit inflections preserve readable, inspectable rules.
GROUPS = {
    "decision": "approve approves approved adopt adopts adopted enact enacted finalize finalizes finalized reject rejects rejected authorize authorizes authorized",
    "proposal": "propose proposes proposed consult consultation plans planned plan pledge pledges pledged",
    "change": "cut cuts reduce reduces reduced raise raises raised hike hikes increase increases increased decrease decreases decreased hold holds held keep keeps kept",
    "release": "release releases released publish publishes published report reports reported announce announces announced issue issues issued",
    "build": "build builds building expand expands expanded expansion invest invests investment invest­ment spending spend spends open opens opened commit commits committed",
    "disrupt": "close closes closed closure shutdown outage suspend suspends suspended shortage disruption disrupted",
    "result": "rose rise rises rising fall falls fell falling grew grow growth declined declines increased decreased",
    "research": "research researchers study studies scientists research team trial trials",
    "commercial": "licensing licensed license commercial commercialization deployment prototype production manufacturer industrial",
}
LEX = {k: set(v.lower().replace("\u00ad", "").split()) for k, v in GROUPS.items()}

# A rule requires an action and an object in the same statement.
# Actor requirements prevent a generic rate or policy reference becoming a decision.
RULES = (
    ("Monetary policy", ("change", "release"), "rates|rate|monetary policy|minutes|economic projections|policy rate|statement|rate decision",
     "central bank|federal reserve|federal open market committee|fomc|ecb|bank of england|bank of japan|bank of canada|reserve bank|rbi"),
    ("Economic statistics", ("release", "result"), "inflation|producer prices|consumer prices|ppi|cpi|gdp|employment|retail sales|industrial production", ""),
    ("Government policy", ("decision", "proposal", "release"), "regulation|regulations|rules|legislation|subsidies|tariffs|policy|funding|tax", "government|regulator|commission|agency|ministry|parliament|fda|treasury"),
    ("Government policy", ("decision",), "drug|treatment|medicine|application", "fda|regulator|agency"),
    ("Corporate disclosure", ("release", "result"), "earnings|quarterly results|financial results|revenue|net income|profit warning", ""),
    ("Corporate development", ("build", "release", "decision"), "factory|plant|capacity|acquisition|merger|facility|investment", ""),
    ("Industry development", ("result", "disrupt"), "production|output|supply|demand|shipments|exports|sales|prices|factory|plant", ""),
    ("Academic research", ("release", "result", "research"), "research|study|studies|trial|trials|researchers|scientists", ""),
    ("Administrative", ("release", "proposal"), "appointments|membership|handbook|definitions|administrative notice", ""),
)
TOKEN = re.compile(r"[a-z0-9]+", re.I)


def tokens(text):
    return TOKEN.findall(plain(text).lower())


def phrase_hits(words, options):
    hits = []
    for phrase in options.split("|"):
        parts = tokens(phrase)
        for i in range(len(words)-len(parts)+1):
            if words[i:i+len(parts)] == parts:
                hits.append((i, phrase))
    return hits


def status(words):
    if set(words) & {"not", "denied", "denies", "false", "rumored", "rumoured"}:
        return "negated or disputed"
    if set(words) & {"could", "might", "may", "hypothetical", "would"}:
        return "hypothetical"
    if set(words) & {"previously", "historical", "historically", "formerly"}:
        return "historical"
    if set(words) & (LEX["proposal"] | {"will", "scheduled", "expects"}):
        return "proposed"
    return "reported"


def recognize(article, evidence):
    events = []
    for p in evidence:
        words = tokens(p["text"])
        if p["field"] == "title":
            # Named document titles identify a publication, not its economic outcome.
            named = phrase_hits(words, "minutes of the federal open market committee|fomc statement|fomc minutes|monetary policy statement|monetary policy decision")
            series = phrase_hits(words, "producer price index|consumer price index|employment situation")
            if named:
                events.append({"category":"Monetary policy","status":status(words),"action":"document identification",
                               "object":named[0][1],"actor":None,"evidence":[p["id"]]})
            if series and not phrase_hits(words, "handbook|definitions|methodology|technical guide"):
                events.append({"category":"Economic statistics","status":status(words),"action":"series publication",
                               "object":series[0][1],"actor":None,"evidence":[p["id"]]})
        for category, actions, objects, actors in RULES:
            action_hits = [(i, w) for i,w in enumerate(words)
                           if any(w in LEX[a] for a in actions)
                           and not (w in {"report", "release", "study"} and i > 0
                                    and words[i-1] in {"the", "a", "previous", "latest", "prior"})]
            object_hits = phrase_hits(words, objects)
            actor_hits = phrase_hits(words, actors) if actors else []
            if not action_hits or not object_hits or (actors and not actor_hits):
                continue
            pair = min(((abs(i-j), a, o) for i,a in action_hits for j,o in object_hits if i != j), default=None)
            if not pair or pair[0] > 18:
                continue
            event = {"category": category, "status": status(words), "evidence": [p["id"]],
                     "action": pair[1], "object": pair[2],
                     "actor": actor_hits[0][1] if actor_hits else None}
            if category == "Academic research":
                event["commercial_evidence"] = bool(phrase_hits(words,
                    "licensing agreement|commercial deployment|industrial production|licensed technology|commercial application|commercial production|manufacture at scale"))
            events.append(event)
        # SEC item codes are event metadata, not evidence of good or bad results.
        host = (urlparse(article.get("url") or "").hostname or "").lower()
        if host == "sec.gov" or host.endswith(".sec.gov"):
            for code, category in (("2.02", "Corporate disclosure"), ("5.02", "Corporate development"),
                                   ("1.01","Corporate development"), ("2.01","Corporate development"),
                                   ("2.03","Corporate development"), ("2.05","Corporate development"),
                                   ("2.06","Corporate development"), ("7.01","Corporate filing"),
                                   ("8.01","Corporate filing")):
                if re.search(r"\bItem\s+" + re.escape(code) + r"\b", p["text"], re.I):
                    events.append({"category": category, "status": "reported", "action": "filing item",
                                   "object": code, "actor": "SEC filing", "evidence": [p["id"]]})
    # Prefer headline evidence, then current statements. Retain all candidates.
    locations = {p["id"]: p["field"] for p in evidence}
    events.sort(key=lambda e: (e["status"] not in ("reported", "proposed"),
                               locations[e["evidence"][0]] != "title",
                               e["category"] == "Academic research"))
    return events


def assess_relevance(events):
    usable = [e for e in events if e["status"] in ("reported", "proposed")]
    economic = [e for e in usable if e["category"] not in ("Academic research", "Administrative", "Corporate filing")]
    commercial = [e for e in usable if e["category"] == "Academic research" and e.get("commercial_evidence")]
    if economic or commercial:
        return "potentially relevant", "event evidence; magnitude and consequences still require assessment"
    if usable and all(e["category"] == "Administrative" for e in usable):
        return "not relevant", "only administrative activity identified"
    return "insufficient", "no adequately supported economic event identified"
