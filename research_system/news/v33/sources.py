"""Source onboarding metadata. This module never fetches or activates feeds."""
import json
from research_system.config import PROJECT_ROOT

def candidates():
    with (PROJECT_ROOT / "config" / "phase_3_3b_sources.json").open(encoding="utf-8-sig") as stream:
        return json.load(stream)["candidates"]

def ready_for_pilot(record):
    """A custodian must document access checks and a successful isolated parser test."""
    from urllib.parse import urlparse
    return (record.get("kind") in ("RSS", "Atom", "public API")
            and urlparse(record.get("url", "")).scheme == "https"
            and bool(record.get("access_review"))
            and bool(record.get("endpoint_checked_at"))
            and bool(record.get("parser_test_reference"))
            and record.get("stage") == "pilot-approved")
