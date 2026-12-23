"""Candidate inspection only. Never retrieves feed bodies or activates sources."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
import httpx
from research_system.config import PROJECT_ROOT


def candidates():
    return json.loads((PROJECT_ROOT / "config/phase_3_3c_sources.json").read_text(encoding="utf-8-sig"))["candidates"]


def inspect_endpoint(client, candidate):
    result = {**candidate, "checked_at": datetime.now(timezone.utc).isoformat(),
              "activation": "inactive", "access_review": "manual review required",
              "language_support": "English rules only", "feed_parsed": False}
    try:
        # HEAD only, no redirect following or response-body reading.
        with client.stream("HEAD", candidate["endpoint"], follow_redirects=False) as response:
            result.update(status=response.status_code, content_type=response.headers.get("content-type"),
                          redirect=response.headers.get("location"))
    except httpx.HTTPError as error:
        result.update(status=None, error=f"{type(error).__name__}: {error}")
    return result


def inspect():
    with httpx.Client(timeout=8, headers={"User-Agent":"LocalResearchEndpointReview/1.0"}) as client:
        return [inspect_endpoint(client, c) for c in candidates()]


def record_reviews(path, reviews):
    """Persist endpoint metadata only, after the additive migration."""
    from research_system.database.connection import connect
    with connect(path) as db:
        if db.execute("PRAGMA user_version").fetchone()[0] != 6:
            raise RuntimeError("Schema version 6 required")
        for r in reviews:
            db.execute("INSERT INTO source_pilot_reviews(endpoint,checked_at,details_json) VALUES (?,?,?)",
                       (r["endpoint"],r["checked_at"],json.dumps(r,ensure_ascii=False)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Inspect headers only; no feed collection")
    parser.add_argument("--inspect", action="store_true", required=True)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    reviews = inspect()
    if args.record:
        from research_system.config import DATABASE_PATH
        record_reviews(DATABASE_PATH,reviews)
    print(json.dumps(reviews, indent=2))
