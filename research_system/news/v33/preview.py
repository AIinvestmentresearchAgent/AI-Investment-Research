"""Read-only preview of the current development framework."""
import json
from contextlib import closing
from research_system.config import DATABASE_PATH
from research_system.news.v33.run import configuration, configuration_hash
from research_system.news.v33.scope import load_scope
from research_system.validation.preservation import readonly


def preview(path=DATABASE_PATH):
    scope = load_scope()
    ids = sorted(scope)
    marks = ",".join("?" for _ in ids)
    with closing(readonly(path)) as db:
        rows = db.execute(f"""SELECT a.id, a.title, a.url, d.as_of, d.result_json
            FROM development_assessments d JOIN news_articles a ON a.id=d.article_id
            WHERE d.config_hash=? AND a.id IN ({marks})
            ORDER BY d.as_of DESC, d.id DESC""", [configuration_hash(configuration()), *ids]).fetchall()
    seen, results = set(), []
    for article_id, title, url, as_of, body in rows:
        if article_id not in seen:
            seen.add(article_id)
            results.append({"id": article_id, "title": title, "url": url, "as_of": as_of, "result": json.loads(body)})
    return results
