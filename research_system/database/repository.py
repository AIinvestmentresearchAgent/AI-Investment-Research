"""Save and retrieve records through a small, shared SQLite interface."""

from pathlib import Path
import json
from typing import Any

from research_system.config import DATABASE_PATH
from research_system.database.connection import connect
from research_system.database.schema import TABLES


def _table(name: str) -> str:
    if name not in TABLES:
        raise ValueError(f"Unknown table: {name}")
    return name


def save_record(table: str, values: dict[str, Any], path: Path = DATABASE_PATH) -> int:
    """Insert a record and return its new ID. Required fields depend on the table."""
    table = _table(table)
    with connect(path) as connection:
        columns = {row["name"] for row in connection.execute(f"PRAGMA table_info({table})")}
        if not values or not set(values).issubset(columns - {"id"}):
            raise ValueError("Provide valid record fields, excluding id")
        names = list(values)
        placeholders = ", ".join("?" for _ in names)
        fields = ", ".join(names)
        cursor = connection.execute(
            f"INSERT INTO {table} ({fields}) VALUES ({placeholders})", tuple(values[name] for name in names)
        )
        return int(cursor.lastrowid)


def get_record(table: str, record_id: int, path: Path = DATABASE_PATH) -> dict | None:
    table = _table(table)
    with connect(path) as connection:
        row = connection.execute(f"SELECT * FROM {table} WHERE id = ?", (record_id,)).fetchone()
        return dict(row) if row else None


def list_records(table: str, limit: int = 100, path: Path = DATABASE_PATH) -> list[dict]:
    table = _table(table)
    if limit < 1:
        raise ValueError("Limit must be positive")
    with connect(path) as connection:
        rows = connection.execute(f"SELECT * FROM {table} ORDER BY id DESC LIMIT ?", (limit,))
        return [dict(row) for row in rows]


def record_counts(path: Path = DATABASE_PATH) -> dict[str, int]:
    with connect(path) as connection:
        return {table: connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for table in TABLES}


def find_article(url: str, canonical_url: str, path: Path = DATABASE_PATH) -> dict | None:
    with connect(path) as connection:
        row = connection.execute(
            "SELECT * FROM news_articles WHERE url = ? OR canonical_url = ? LIMIT 1", (url, canonical_url)
        ).fetchone()
        return dict(row) if row else None


def get_or_create_source(name: str, feed_url: str, path: Path = DATABASE_PATH) -> int:
    with connect(path) as connection:
        connection.execute("INSERT OR IGNORE INTO news_sources (name, website_url) VALUES (?, ?)", (name, feed_url))
        return connection.execute("SELECT id FROM news_sources WHERE website_url = ?", (feed_url,)).fetchone()[0]


def recent_news(limit: int = 100, path: Path = DATABASE_PATH) -> list[dict]:
    with connect(path) as connection:
        rows = connection.execute(
            "SELECT a.*, s.name AS publisher, s.website_url AS feed_url FROM news_articles a "
            "JOIN news_sources s ON s.id = a.source_id ORDER BY a.retrieved_at DESC, a.id DESC LIMIT ?", (limit,)
        )
        return [dict(row) for row in rows]


def sector_coverage(path: Path = DATABASE_PATH) -> dict[str, int]:
    """Count articles mentioning each sector, including secondary classifications."""
    counts = {}
    with connect(path) as connection:
        for row in connection.execute("SELECT primary_sector, secondary_sectors FROM news_articles"):
            sectors = {row["primary_sector"]} if row["primary_sector"] else set()
            try:
                sectors.update(json.loads(row["secondary_sectors"] or "[]"))
            except (ValueError, TypeError):
                pass
            for sector in sectors:
                counts[sector] = counts.get(sector, 0) + 1
    return counts


def latest_news_run(path: Path = DATABASE_PATH) -> dict | None:
    with connect(path) as connection:
        row = connection.execute(
            "SELECT report FROM agent_reports WHERE agent_name = 'news_researcher' ORDER BY id DESC LIMIT 1"
        ).fetchone()
        return json.loads(row[0]) if row else None


def classification_fields(result: dict) -> dict:
    """Map a complete assessment to database fields, including the v2 impact column."""
    return {"primary_sector": result["primary_sector"], "secondary_sectors": json.dumps(result["secondary_sectors"]),
            "themes": json.dumps(result["themes"]), "impact": None if result["impact"] == "uncertain" else result["impact"],
            "impact_assessment": result["impact"], "relevance": result["relevance"],
            "classification_reason": result["classification_reason"], "event_type": result["event_type"],
            "classification_evidence": json.dumps(result["classification_evidence"]),
            "classification_confidence": result["classification_confidence"],
            "impact_explanation": json.dumps(result["impact_explanation"])}


def update_article_classification(article_id: int, result: dict, path: Path = DATABASE_PATH) -> None:
    """Update derived labels only, leaving original article data unchanged."""
    with connect(path) as connection:
        fields = classification_fields(result)
        assignments = ", ".join(f"{key} = ?" for key in fields)
        connection.execute(f"UPDATE news_articles SET {assignments} WHERE id = ?", (*fields.values(), article_id))
