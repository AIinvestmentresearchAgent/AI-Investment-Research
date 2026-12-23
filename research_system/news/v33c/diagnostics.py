"""Development diagnostics only. No independent accuracy measurements."""
import argparse
import json
from collections import Counter
from contextlib import closing
from datetime import date
from research_system.config import DATABASE_PATH
from research_system.news.v33.scope import load_scope
from research_system.news.v33c.fingerprint import build_id
from research_system.validation.preservation import readonly


def diagnostics(path, as_of):
    scope = load_scope()
    with closing(readonly(path)) as db:
        rows = db.execute("""SELECT article_id,result_json FROM contextual_assessments
            WHERE build_id=? AND as_of=? ORDER BY article_id""",(build_id(),str(as_of))).fetchall()
    results = [json.loads(body) for aid,body in rows if aid in scope]
    counts = lambda values: dict(sorted(Counter(values).items()))
    return {"scope": "Development diagnostics only. No independent accuracy metrics.",
            "build_id": build_id(), "as_of": str(as_of), "articles": len(results),
            "relevance": counts(r["relevance_decision"] for r in results),
            "primary_events": counts(r["events"][0]["category"] if r["events"] else "Unclassified" for r in results),
            "event_status": counts(e["status"] for r in results for e in r["events"]),
            "impact": counts(r["impact"] for r in results),
            "sector_candidates": counts(s for r in results for s in r["sectors"]),
            "articles_with_mechanisms": sum(bool(r["mechanisms"]) for r in results),
            "mechanisms": sum(len(r["mechanisms"]) for r in results),
            "merged_supporting_passages": sum(max(0,len(m["evidence"])-1) for r in results for m in r["mechanisms"]),
            "complete_scores": sum(r["scoring"]["complete"] for r in results),
            "component_availability": {k: sum(r["scoring"]["components"][k]["score"] is not None for r in results)
                for k in ("economic_materiality","industry_exposure","event_significance","geographic_reach","freshness","evidence_quality")},
            "date_basis": counts(r["dates"]["basis"] for r in results),
            "historical": sum(r["dates"]["historical"] for r in results),
            "future_events": sum(r["dates"]["future_event"] for r in results),
            "conflicting_dates": sum(bool(r["dates"]["conflicts"]) for r in results)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--as-of", type=date.fromisoformat, required=True)
    args = parser.parse_args()
    print(json.dumps(diagnostics(DATABASE_PATH,args.as_of),indent=2))
