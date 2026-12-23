"""Capture the exact local rules and inputs used by the development assessment."""
import hashlib
import json
import sys
from pathlib import Path
from research_system.config import PROJECT_ROOT
from research_system.news.v33.scope import input_hash


def manifest():
    folder = Path(__file__).parent
    paths = [*sorted(folder.glob("*.py")),
             PROJECT_ROOT / "research_system/news/v33/scope.py",
             PROJECT_ROOT / "research_system/config.py",
             PROJECT_ROOT / "config/phase_3_3b_scope.json",
             PROJECT_ROOT / "config/scoring.toml",
             PROJECT_ROOT / "config/phase_3_3c_rules.toml",
             PROJECT_ROOT / "config/phase_3_3c_sources.json"]
    files = {str(p.relative_to(PROJECT_ROOT)).replace("\\","/"): p.read_bytes().decode("utf-8") for p in paths}
    return {"python": sys.version, "files": files}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(",",":")).encode()).hexdigest()


def build_id():
    return digest(manifest())


def article_fingerprint(article):
    return input_hash(article)
