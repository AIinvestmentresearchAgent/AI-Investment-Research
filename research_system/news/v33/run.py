"""Run only the frozen 424-article development scope. Never reads review studies."""
import argparse
import hashlib
import json
import tomllib
from contextlib import closing
from datetime import date, datetime, timezone
from pathlib import Path

from research_system.config import DATABASE_PATH, PROJECT_ROOT
from research_system.database.connection import connect
from research_system.database.initialize import initialize_database
from research_system.news.v33.interpret import assess
from research_system.news.v33.scope import load_scope, verify_article, input_hash
from research_system.validation.preservation import readonly, verify_backup, snapshot, check_preservation


def configuration():
    with (PROJECT_ROOT / "config" / "scoring.toml").open("rb") as stream:
        return tomllib.load(stream)["weights"]


def configuration_hash(weights):
    folder = Path(__file__).parent
    digest = hashlib.sha256(json.dumps(weights, sort_keys=True).encode())
    for name in ("interpret.py", "scoring.py", "scope.py"):
        digest.update((folder / name).read_bytes())
    return digest.hexdigest()


def scoped_articles(path, scope):
    ids = sorted(scope)
    placeholders = ",".join("?" for _ in ids)
    with closing(readonly(path)) as db:
        db.row_factory = __import__("sqlite3").Row
        rows = db.execute(f"""SELECT a.*, s.name AS publisher FROM news_articles a
            JOIN news_sources s ON s.id=a.source_id WHERE a.id IN ({placeholders}) ORDER BY a.id""", ids)
        articles = [dict(row) for row in rows]
    if len(articles) != len(ids):
        raise ValueError("Development scope contains missing articles")
    for article in articles:
        verify_article(article, scope)
    return articles


def run(path=DATABASE_PATH, backup=None, as_of=None):
    path = Path(path)
    as_of = as_of or datetime.now(timezone.utc).date()
    scope = load_scope()
    if len(scope) != 424:
        raise ValueError("Expected the approved 424 development records")
    articles = scoped_articles(path, scope)
    weights = configuration()
    config_hash = configuration_hash(weights)
    results = [(a, assess(a, as_of, weights)) for a in articles]
    if backup is None:
        raise ValueError("A verified pre-migration backup is required")
    before = verify_backup(path, backup)
    initialize_database(path, verified_backup=Path(backup))
    timestamp = datetime.now(timezone.utc).isoformat()
    with connect(path) as db:
        for article, result in results:
            db.execute("""INSERT OR IGNORE INTO development_assessments
                (article_id, framework, config_hash, input_hash, as_of, created_at, result_json)
                VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (article["id"], result["framework"], config_hash, input_hash(article), str(as_of),
                 timestamp, json.dumps(result, ensure_ascii=False, sort_keys=True)))
        if db.execute("PRAGMA foreign_key_check").fetchall():
            raise RuntimeError("Foreign-key check failed")
    after = snapshot(path)
    checks = check_preservation(path, backup)
    preserved = {name: item["table_present"] and item["original"] == item["preserved"]
                 for name, item in checks.items()}
    if not all(preserved.values()):
        raise RuntimeError("Original table fingerprints changed. Stop and review backup.")
    return {"articles": len(results), "as_of": str(as_of), "config_hash": config_hash,
            "original_tables_preserved": preserved, "new_rows": after["development_assessments"]["count"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--backup", required=True, type=Path)
    parser.add_argument("--as-of", type=date.fromisoformat)
    args = parser.parse_args()
    print(json.dumps(run(backup=args.backup, as_of=args.as_of), indent=2))
