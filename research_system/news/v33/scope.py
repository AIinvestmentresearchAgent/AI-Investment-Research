import hashlib
import json
from research_system.config import PROJECT_ROOT

SCOPE_PATH = PROJECT_ROOT / "config" / "phase_3_3b_scope.json"
FIELDS = ("id","source_id","title","url","summary","published_at","retrieved_at","canonical_url")

def input_hash(article):
    return hashlib.sha256(json.dumps({k:article.get(k) for k in FIELDS}, ensure_ascii=False,
                          sort_keys=True,separators=(",",":")).encode()).hexdigest()

def load_scope(path=SCOPE_PATH):
    data=json.loads(path.read_text(encoding="utf-8"))
    scope={int(k):v for k,v in data["articles"].items()}
    if len(scope)!=data["count"] or not scope:
        raise ValueError("Invalid development scope")
    return scope

def verify_article(article, scope):
    if scope.get(article["id"]) != input_hash(article):
        raise ValueError("Article outside approved scope or changed")
