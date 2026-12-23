"""Read-only development diagnostics, explicitly not accuracy measurements."""
import json
from collections import Counter
from contextlib import closing

from research_system.config import DATABASE_PATH
from research_system.news.v33.run import configuration, configuration_hash
from research_system.news.v33.scope import load_scope
from research_system.validation.preservation import readonly


def diagnostics(path=DATABASE_PATH, as_of=None):
    scope = load_scope()
    config = configuration_hash(configuration())
    with closing(readonly(path)) as db:
        rows = db.execute("""SELECT article_id, result_json FROM development_assessments
            WHERE config_hash=? AND as_of=? ORDER BY article_id""", (config, as_of)).fetchall()
    results = [json.loads(body) for article_id, body in rows if article_id in scope]
    counts = lambda seq: dict(sorted(Counter(seq).items()))
    return {"scope": "Development diagnostics only. No independent reference labels or accuracy metrics.",
            "articles": len(results), "relevance_decisions": counts(r["relevance_decision"] for r in results),
            "events": counts(r["primary_event"] or "Unclassified" for r in results),
            "sectors_any": counts(s for r in results for s in r["sector_candidates"]),
            "impact": counts(r["impact"] for r in results),
            "confidence": counts(r["interpretation_confidence"] for r in results),
            "complete_scores": sum(r["scoring"]["complete"] for r in results),
            "conditional_mechanisms": sum(bool(r["effects"]) for r in results)}


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--as-of", required=True)
    args = parser.parse_args()
    print(json.dumps(diagnostics(as_of=args.as_of), indent=2))
