"""Append-only storage for new assessments and their supporting evidence."""

import json
from datetime import datetime, timezone

from research_system.config import DATABASE_PATH
from research_system.database.connection import connect


def save_assessment(article_id, result, path=DATABASE_PATH):
    now = datetime.now(timezone.utc).isoformat()
    with connect(path) as db:
        cursor = db.execute(
            """INSERT OR IGNORE INTO news_assessments
            (article_id, framework_version, config_hash, assessed_at, as_of, economic_relevance,
             economic_min, economic_max, research_priority_score, score_min, score_max,
             research_priority_display, interpretation_confidence, completeness, impact_outcome,
             event_date, date_provenance, details) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (article_id, result["framework_version"], result["config_hash"], now, result["as_of"],
             result["economic_relevance"], result["economic_min"], result["economic_max"],
             result["research_priority_score"], result["score_min"], result["score_max"],
             result["research_priority_display"], result["interpretation_confidence"], result["completeness"],
             result["impact"]["outcome"], result["event_date"], result["date_provenance"], json.dumps(result)))
        if cursor.rowcount == 0:
            return False
        aid = cursor.lastrowid
        weights = result["weights"]
        for dimension, item in result["components"].items():
            db.execute("INSERT INTO assessment_components VALUES (?,?,?,?,?,?)",
                       (aid, dimension, item["score"], weights[dimension], item["explanation"], json.dumps(item["evidence"])))
        filing = result["filing"]
        if filing:
            db.execute("INSERT INTO sec_filing_metadata VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                       (aid, filing["form_type"], filing["cik"], filing["company_name"] if "company_name" in filing else None,
                        filing["accession"], filing["filing_date"], filing["publication_date"], filing["report_period"],
                        json.dumps(filing["item_codes"]), json.dumps(filing["item_descriptions"]),
                        json.dumps(filing["earnings_assessment"])))
        for effect in result["impact"]["effects"]:
            db.execute("""INSERT INTO assessment_effects
                (assessment_id,sector,direction,mechanism,horizon,limitations,interpretation_confidence,evidence)
                VALUES (?,?,?,?,?,?,?,?)""",
                (aid, None, effect["direction"], effect["mechanism"], effect["horizon"], effect["limitations"],
                 result["interpretation_confidence"], json.dumps(effect["evidence"])))
        for evidence in result["evidence"]:
            url = db.execute("SELECT url FROM news_articles WHERE id=?", (article_id,)).fetchone()[0]
            db.execute("INSERT INTO assessment_evidence (assessment_id,category,source_url,excerpt,location) VALUES (?,?,?,?,?)",
                       (aid, evidence["category"], url, evidence["excerpt"], evidence["location"]))
    return True


def assessed_articles(path=DATABASE_PATH):
    with connect(path) as db:
        rows = db.execute("""SELECT a.*, s.name AS publisher, n.id AS assessment_id, n.details AS assessment
            FROM news_articles a JOIN news_sources s ON s.id=a.source_id
            LEFT JOIN news_assessments n ON n.id=(SELECT x.id FROM news_assessments x
                WHERE x.article_id=a.id ORDER BY x.assessed_at DESC, x.id DESC LIMIT 1)
            ORDER BY a.retrieved_at DESC, a.id DESC""")
        return [{**dict(row), "assessment": json.loads(row["assessment"]) if row["assessment"] else None}
                for row in rows]


def assess_all(path=DATABASE_PATH, as_of=None):
    from research_system.news.assessment import assess
    from research_system.news.scoring import load_config
    config = load_config()
    count = 0
    for article in assessed_articles(path):
        count += save_assessment(article["id"], assess(article, as_of, config), path)
    return count
