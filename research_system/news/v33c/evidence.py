"""Source spans are immutable references into the approved article input."""
import hashlib
import html
import re


def plain(text):
    return " ".join(html.unescape(re.sub(r"<[^>]*>", " ", text or "")).split())


def passages(article):
    result = []
    for field in ("title", "summary"):
        value = article.get(field) or ""
        start = 0
        for boundary in [*re.finditer(r"(?<=[.!?])\s+|\n+|<br\s*/?>", value, re.I), None]:
            end = boundary.start() if boundary else len(value)
            raw = value[start:end]
            left = len(raw) - len(raw.lstrip())
            right = len(raw.rstrip())
            if right > left:
                a, b = start + left, start + right
                text = value[a:b]
                key = f"{article['id']}|{field}|{a}|{b}|{text}"
                ref = hashlib.sha256(key.encode()).hexdigest()[:24]
                result.append({"id": ref, "kind": "passage", "field": field, "start": a, "end": b,
                               "text": text, "url": article["url"]})
            if boundary:
                start = boundary.end()
    return result


def validate_evidence(article, evidence):
    for item in evidence:
        value = article.get(item["field"]) or ""
        expected = value if item["kind"] == "metadata" else value[item["start"]:item["end"]]
        if expected != item["text"] or item["url"] != article["url"]:
            raise ValueError("Evidence does not match original article")
