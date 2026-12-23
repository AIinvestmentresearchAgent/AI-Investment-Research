"""Read-only checks against the pre-Phase-3.3B fingerprints."""
import json
from contextlib import closing
from research_system.config import DATABASE_PATH, PROJECT_ROOT
from research_system.validation.preservation import readonly, snapshot, compare_original_tables


def verify():
    baseline = json.loads((PROJECT_ROOT / "reports" / "phase_3_3b_baseline.json").read_text(encoding="utf-8-sig"))
    current = snapshot(DATABASE_PATH)
    with closing(readonly(DATABASE_PATH)) as db:
        integrity = [r[0] for r in db.execute("PRAGMA integrity_check")]
        foreign_keys = db.execute("PRAGMA foreign_key_check").fetchall()
        version = db.execute("PRAGMA user_version").fetchone()[0]
    return {"schema_version": version, "integrity_check": integrity,
            "foreign_key_errors": len(foreign_keys),
            "original_table_fingerprints": compare_original_tables(baseline["tables"], current)}


if __name__ == "__main__":
    result = verify()
    print(json.dumps(result, indent=2))
    if result["integrity_check"] != ["ok"] or result["foreign_key_errors"] or not all(result["original_table_fingerprints"].values()):
        raise SystemExit(1)
