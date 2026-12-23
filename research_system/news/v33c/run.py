"""Run only the frozen development scope with a verified backup."""
import argparse
import hashlib
import json
import sqlite3
import tomllib
from contextlib import closing
from datetime import date, datetime, timezone
from pathlib import Path

from research_system.config import DATABASE_PATH, PROJECT_ROOT
from research_system.database.connection import connect
from research_system.database.migrations import migrate_to_v6
from research_system.news.v33.scope import load_scope, verify_article
from research_system.news.v33c.assessment import assess
from research_system.news.v33c.fingerprint import manifest, digest, article_fingerprint
from research_system.validation.preservation import readonly


def scoped_articles(path, scope):
    ids = sorted(scope)
    marks = ",".join("?" for _ in ids)
    with closing(readonly(path)) as db:
        db.row_factory = sqlite3.Row
        rows = db.execute(f"""SELECT a.* FROM news_articles a
            JOIN news_sources s ON s.id=a.source_id WHERE a.id IN ({marks}) ORDER BY a.id""", ids)
        articles = [dict(row) for row in rows]
    if len(articles) != len(ids):
        raise ValueError("Approved articles missing")
    for article in articles:
        verify_article(article, scope)
    return articles


def snapshot(path):
    """Fingerprint original tables without reading protected benchmark tables."""
    with closing(readonly(path)) as db:
        tables = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")
                  if not r[0].startswith("benchmark_")]
        result = {}
        for name in tables:
            q = '"' + name.replace('"','""') + '"'
            rows = db.execute(f"SELECT * FROM {q} ORDER BY rowid").fetchall()
            data = json.dumps(rows, ensure_ascii=False, default=str, separators=(",",":")).encode()
            result[name] = {"count": len(rows), "sha256": hashlib.sha256(data).hexdigest()}
        return result


def health(path):
    with closing(readonly(path)) as db:
        return {"integrity": db.execute("PRAGMA integrity_check").fetchone()[0],
                "foreign_key_errors": len(db.execute("PRAGMA foreign_key_check").fetchall()),
                "schema_version": db.execute("PRAGMA user_version").fetchone()[0]}


def preservation_check(path, before):
    """Check old rows even when new versioned results were appended."""
    append_only = {"contextual_builds", "contextual_assessments", "contextual_evidence",
                   "economic_mechanisms", "mechanism_evidence", "contextual_components", "component_evidence"}
    after = snapshot(path)
    result = {}
    with closing(readonly(path)) as db:
        for name, old in before.items():
            if name not in append_only:
                result[name] = after.get(name) == old
                continue
            if name not in after or after[name]["count"] < old["count"]:
                result[name] = False
                continue
            q = '"' + name.replace('"','""') + '"'
            rows = db.execute(f"SELECT * FROM {q} ORDER BY rowid LIMIT ?", (old["count"],)).fetchall()
            body = json.dumps(rows, ensure_ascii=False, default=str, separators=(",",":")).encode()
            result[name] = hashlib.sha256(body).hexdigest() == old["sha256"]
    return result


def weights():
    config = tomllib.loads((PROJECT_ROOT / "config/scoring.toml").read_text(encoding="utf-8-sig"))
    return config["weights"]


def rules_configuration():
    return tomllib.loads((PROJECT_ROOT / "config/phase_3_3c_rules.toml").read_text(encoding="utf-8-sig"))["assessment"]


def store(db, article, result, build, stamp):
    payload = json.dumps(result, ensure_ascii=False, sort_keys=True)
    fingerprint = article_fingerprint(article)
    existing = db.execute("""SELECT id,result_json FROM contextual_assessments
        WHERE article_id=? AND build_id=? AND input_hash=? AND as_of=?""",
        (article["id"], build, fingerprint, result["as_of"])).fetchone()
    if existing:
        if existing["result_json"] != payload:
            raise RuntimeError("Identical inputs produced different results")
        return False
    assessment_id = db.execute("""INSERT INTO contextual_assessments
        (article_id,build_id,input_hash,as_of,created_at,result_json) VALUES (?,?,?,?,?,?)""",
        (article["id"], build, fingerprint, result["as_of"], stamp, payload)).lastrowid
    refs = {}
    for p in result["evidence"]:
        refs[p["id"]] = db.execute("""INSERT INTO contextual_evidence
            (assessment_id,evidence_key,kind,field,start_offset,end_offset,passage,source_url)
            VALUES (?,?,?,?,?,?,?,?)""", (assessment_id,p["id"],p["kind"],p["field"],p["start"],
            p["end"],p["text"],p["url"])).lastrowid
    for m in result["mechanisms"]:
        mid = db.execute("""INSERT INTO economic_mechanisms (assessment_id,rule,direction,details)
            VALUES (?,?,?,?)""", (assessment_id,m["rule"],m["direction"],json.dumps(m,ensure_ascii=False))).lastrowid
        for ref in m["evidence"]:
            db.execute("INSERT INTO mechanism_evidence VALUES (?,?)",(mid,refs[ref]))
    for name,c in result["scoring"]["components"].items():
        db.execute("""INSERT INTO contextual_components
            (assessment_id,dimension,rule,score,weight,explanation,missing_json) VALUES (?,?,?,?,?,?,?)""",
            (assessment_id,name,c["rule"],c["score"],c["weight"],c["explanation"],json.dumps(c["missing"])))
        for ref in c["evidence"]:
            db.execute("INSERT INTO component_evidence VALUES (?,?,?)",(assessment_id,name,refs[ref]))
    return True


def run(path, backup, as_of):
    path, backup = Path(path), Path(backup)
    if path.resolve() == backup.resolve() or not path.is_file() or not backup.is_file():
        raise ValueError("Distinct existing database and verified backup required")
    before = snapshot(path)
    if snapshot(backup) != before or health(backup)["integrity"] != "ok" or health(backup)["foreign_key_errors"]:
        raise RuntimeError("Backup does not match database or failed integrity checks")
    scope = load_scope()
    rules = rules_configuration()
    if rules["version"] != "3.3c.1" or rules["scope_count"] != 424 or len(scope) != rules["scope_count"]:
        raise ValueError("Expected exactly 424 approved records")
    articles = scoped_articles(path, scope)
    config = weights()
    results = [(a,assess(a,as_of,config)) for a in articles]
    build_manifest = manifest()
    build = digest(build_manifest)
    version = health(path)["schema_version"]
    if version not in (5,6):
        raise RuntimeError("Expected schema 5 or 6")
    if version == 5:
        with connect(path) as db:
            migrate_to_v6(db)
    stamp = datetime.now(timezone.utc).isoformat()
    with connect(path) as db:
        db.execute("INSERT OR IGNORE INTO contextual_builds VALUES (?,?,?)",
                   (build,json.dumps(build_manifest,ensure_ascii=False,sort_keys=True),stamp))
        inserted = sum(store(db,a,r,build,stamp) for a,r in results)
        if db.execute("PRAGMA foreign_key_check").fetchall():
            raise RuntimeError("Foreign-key check failed")
    preserved = preservation_check(path, before)
    if not all(preserved.values()):
        raise RuntimeError("Original data changed; retain backup and investigate")
    return {"build_id": build, "as_of": str(as_of), "assessed": len(results), "inserted": inserted,
            "preserved": preserved, "health": health(path)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--backup", required=True, type=Path)
    parser.add_argument("--as-of", required=True, type=date.fromisoformat)
    args = parser.parse_args()
    print(json.dumps(run(DATABASE_PATH,args.backup,args.as_of),indent=2))
