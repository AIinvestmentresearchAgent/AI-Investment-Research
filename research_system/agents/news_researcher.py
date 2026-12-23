"""Run the news researcher once and record per-feed outcomes."""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import httpx

from research_system.config import DATABASE_PATH
from research_system.database.initialize import initialize_database
from research_system.database.repository import classification_fields, find_article, get_or_create_source, save_record
from research_system.database.assessments import assess_all, save_assessment
from research_system.news.assessment import assess
from research_system.news.classifier import classify
from research_system.news.collector import fetch_feed
from research_system.news.sources import SOURCES


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def store_article(article: dict, source_id: int, path: Path = DATABASE_PATH) -> bool:
    if find_article(article["url"], article["canonical_url"], path):
        return False
    result = classify(article["title"], article.get("summary", ""))
    article_id = save_record("news_articles", {**article, **classification_fields(result), "source_id": source_id, "retrieved_at": utc_now()}, path)
    save_assessment(article_id, assess(article), path)
    return True


def run_news_research(path: Path = DATABASE_PATH, sources=SOURCES, client=None) -> dict:
    initialize_database(path)
    if client is None:
        with httpx.Client(timeout=25, follow_redirects=True, headers={"User-Agent": "LocalInvestmentResearch/1.0"}) as own_client:
            return run_news_research(path, sources, own_client)
    report = {"started_at": utc_now(), "feeds": []}
    for source in sources:
        outcome = {"name": source.name, "url": source.url, "region": source.region,
                   "status": "failed", "found": 0, "saved": 0, "duplicates": 0, "warnings": []}
        try:
            articles, warnings = fetch_feed(client, source.url)
            outcome["warnings"] = warnings
            outcome["found"] = len(articles)
            if not articles:
                raise ValueError("Feed contained no usable articles")
            source_id = get_or_create_source(source.name, source.url, path)
            for article in articles:
                if store_article(article, source_id, path):
                    outcome["saved"] += 1
                else:
                    outcome["duplicates"] += 1
            outcome["status"] = "partial" if warnings else "ok"
        except (httpx.HTTPError, ValueError, OSError) as error:
            outcome["error"] = str(error)
        except Exception as error:
            outcome["error"] = f"{type(error).__name__}: {error}"
        report["feeds"].append(outcome)
    report["finished_at"] = utc_now()
    save_record("agent_reports", {"agent_name": "news_researcher", "report": json.dumps(report)}, path)
    return report


def reclassify_news(path: Path = DATABASE_PATH) -> int:
    initialize_database(path)
    # Append a versioned assessment. Historical article labels remain untouched.
    return assess_all(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Collect public news feeds once")
    parser.add_argument("--reclassify", action="store_true", help="Refresh derived labels without fetching feeds")
    args = parser.parse_args()
    print(f"Reclassified {reclassify_news()} articles" if args.reclassify else json.dumps(run_news_research(), indent=2))
