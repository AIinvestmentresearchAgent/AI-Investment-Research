"""Add news classifications without replacing existing records."""

import sqlite3


def migrate_to_v2(connection: sqlite3.Connection) -> None:
    connection.execute("BEGIN IMMEDIATE")
    for definition in (
        "canonical_url TEXT", "primary_sector TEXT", "secondary_sectors TEXT",
        "themes TEXT", "impact TEXT CHECK (impact IN ('positive', 'negative', 'neutral'))",
        "relevance INTEGER CHECK (relevance BETWEEN 1 AND 10)", "classification_reason TEXT",
    ):
        connection.execute(f"ALTER TABLE news_articles ADD COLUMN {definition}")
    connection.execute("CREATE UNIQUE INDEX news_canonical_url ON news_articles(canonical_url) WHERE canonical_url IS NOT NULL")
    connection.execute("PRAGMA user_version = 2")


def migrate_to_v3(connection: sqlite3.Connection) -> None:
    """Add detailed assessments while retaining the original article columns."""
    connection.execute("BEGIN IMMEDIATE")
    for definition in (
        "event_type TEXT", "classification_evidence TEXT", "classification_confidence TEXT",
        "impact_assessment TEXT CHECK (impact_assessment IN ('positive', 'negative', 'neutral', 'uncertain'))",
        "impact_explanation TEXT",
    ):
        connection.execute(f"ALTER TABLE news_articles ADD COLUMN {definition}")
    connection.execute("PRAGMA user_version = 3")


V4_STATEMENTS = (
    """CREATE TABLE news_assessments (
        id INTEGER PRIMARY KEY, article_id INTEGER NOT NULL REFERENCES news_articles(id),
        framework_version TEXT NOT NULL, config_hash TEXT NOT NULL, assessed_at TEXT NOT NULL,
        as_of TEXT NOT NULL, economic_relevance REAL, economic_min REAL NOT NULL, economic_max REAL NOT NULL,
        research_priority_score REAL, score_min REAL NOT NULL, score_max REAL NOT NULL,
        research_priority_display INTEGER, interpretation_confidence TEXT NOT NULL,
        completeness TEXT NOT NULL, impact_outcome TEXT NOT NULL, event_date TEXT, date_provenance TEXT NOT NULL,
        details TEXT NOT NULL, UNIQUE(article_id, framework_version, config_hash, as_of))""",
    """CREATE TABLE sec_filing_metadata (
        assessment_id INTEGER PRIMARY KEY REFERENCES news_assessments(id), form_type TEXT, cik TEXT,
        company_name TEXT, accession TEXT, filing_date TEXT, publication_date TEXT, report_period TEXT,
        item_codes TEXT NOT NULL, evidence TEXT NOT NULL, earnings_assessment TEXT NOT NULL)""",
    """CREATE TABLE assessment_components (
        assessment_id INTEGER NOT NULL REFERENCES news_assessments(id), dimension TEXT NOT NULL,
        score REAL CHECK(score BETWEEN 0 AND 100), weight REAL NOT NULL, explanation TEXT NOT NULL,
        evidence TEXT NOT NULL, PRIMARY KEY(assessment_id, dimension))""",
    """CREATE TABLE assessment_effects (
        id INTEGER PRIMARY KEY, assessment_id INTEGER NOT NULL REFERENCES news_assessments(id),
        sector TEXT, direction TEXT NOT NULL, mechanism TEXT NOT NULL, horizon TEXT,
        limitations TEXT NOT NULL, interpretation_confidence TEXT NOT NULL, evidence TEXT NOT NULL)""",
    """CREATE TABLE assessment_evidence (
        id INTEGER PRIMARY KEY, assessment_id INTEGER NOT NULL REFERENCES news_assessments(id),
        category TEXT NOT NULL, source_url TEXT NOT NULL, excerpt TEXT NOT NULL, location TEXT NOT NULL)""",
    """CREATE TABLE benchmark_membership (
        article_id INTEGER PRIMARY KEY REFERENCES news_articles(id), event_group TEXT NOT NULL,
        sample_purpose TEXT NOT NULL, split TEXT NOT NULL, seed INTEGER NOT NULL, protocol TEXT NOT NULL)""",
    """CREATE TABLE benchmark_labels (
        id INTEGER PRIMARY KEY, article_id INTEGER NOT NULL REFERENCES news_articles(id),
        reviewer TEXT NOT NULL, origin TEXT NOT NULL CHECK(origin IN ('human-verified','provisional','automated')),
        created_at TEXT NOT NULL, labels TEXT NOT NULL, UNIQUE(article_id, reviewer))""",
    "CREATE INDEX assessment_article_idx ON news_assessments(article_id, assessed_at)",
)


def migrate_to_v4(connection: sqlite3.Connection) -> None:
    """Execute individual DDL statements in one transaction, including the version change."""
    connection.execute("BEGIN IMMEDIATE")
    for statement in V4_STATEMENTS:
        connection.execute(statement)
    if connection.execute("PRAGMA foreign_key_check").fetchall():
        raise RuntimeError("Foreign-key check failed during migration")
    connection.execute("PRAGMA user_version = 4")


def migrate_to_v5(connection: sqlite3.Connection) -> None:
    """Add isolated development outputs without rewriting historical assessments."""
    connection.execute("BEGIN IMMEDIATE")
    connection.execute("""CREATE TABLE development_assessments (
        id INTEGER PRIMARY KEY, article_id INTEGER NOT NULL REFERENCES news_articles(id),
        framework TEXT NOT NULL, config_hash TEXT NOT NULL, input_hash TEXT NOT NULL,
        as_of TEXT NOT NULL, created_at TEXT NOT NULL, result_json TEXT NOT NULL,
        UNIQUE(article_id, framework, config_hash, input_hash, as_of))""")
    connection.execute("CREATE INDEX development_article_idx ON development_assessments(article_id)")
    if connection.execute("PRAGMA foreign_key_check").fetchall():
        raise RuntimeError("Foreign-key check failed during migration")
    connection.execute("PRAGMA user_version = 5")

def migrate_to_v6(connection: sqlite3.Connection) -> None:
    """Add isolated Phase 3.3C evidence and assessment records in one transaction."""
    connection.execute("BEGIN IMMEDIATE")
    statements = (
        """CREATE TABLE contextual_builds (
            id TEXT PRIMARY KEY, manifest_json TEXT NOT NULL, created_at TEXT NOT NULL)""",
        """CREATE TABLE contextual_assessments (
            id INTEGER PRIMARY KEY, article_id INTEGER NOT NULL REFERENCES news_articles(id),
            build_id TEXT NOT NULL REFERENCES contextual_builds(id), input_hash TEXT NOT NULL,
            as_of TEXT NOT NULL, created_at TEXT NOT NULL, result_json TEXT NOT NULL,
            UNIQUE(article_id, build_id, input_hash, as_of))""",
        """CREATE TABLE contextual_evidence (
            id INTEGER PRIMARY KEY, assessment_id INTEGER NOT NULL REFERENCES contextual_assessments(id),
            evidence_key TEXT NOT NULL, kind TEXT NOT NULL, field TEXT NOT NULL, start_offset INTEGER,
            end_offset INTEGER, passage TEXT NOT NULL, source_url TEXT NOT NULL,
            UNIQUE(assessment_id, evidence_key))""",
        """CREATE TABLE economic_mechanisms (
            id INTEGER PRIMARY KEY, assessment_id INTEGER NOT NULL REFERENCES contextual_assessments(id),
            rule TEXT NOT NULL, direction TEXT NOT NULL CHECK(direction IN ('positive','negative')),
            details TEXT NOT NULL, UNIQUE(assessment_id, rule))""",
        """CREATE TABLE mechanism_evidence (
            mechanism_id INTEGER NOT NULL REFERENCES economic_mechanisms(id),
            evidence_id INTEGER NOT NULL REFERENCES contextual_evidence(id),
            PRIMARY KEY(mechanism_id, evidence_id))""",
        """CREATE TABLE contextual_components (
            assessment_id INTEGER NOT NULL REFERENCES contextual_assessments(id), dimension TEXT NOT NULL,
            rule TEXT NOT NULL, score REAL CHECK(score BETWEEN 0 AND 100), weight REAL NOT NULL,
            explanation TEXT NOT NULL, missing_json TEXT NOT NULL, PRIMARY KEY(assessment_id, dimension))""",
        """CREATE TABLE component_evidence (
            assessment_id INTEGER NOT NULL, dimension TEXT NOT NULL,
            evidence_id INTEGER NOT NULL REFERENCES contextual_evidence(id),
            FOREIGN KEY(assessment_id, dimension) REFERENCES contextual_components(assessment_id, dimension),
            PRIMARY KEY(assessment_id, dimension, evidence_id))""",
        """CREATE TABLE source_pilot_reviews (
            id INTEGER PRIMARY KEY, endpoint TEXT NOT NULL, checked_at TEXT NOT NULL,
            details_json TEXT NOT NULL, UNIQUE(endpoint, checked_at))""",
        "CREATE INDEX contextual_article_idx ON contextual_assessments(article_id)",
    )
    for statement in statements:
        connection.execute(statement)
    if connection.execute("PRAGMA foreign_key_check").fetchall():
        raise RuntimeError("Foreign-key check failed during migration")
    connection.execute("PRAGMA user_version = 6")
