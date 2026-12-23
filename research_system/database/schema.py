"""Definitions for the first database version."""

SCHEMA_VERSION = 6
TABLES = (
    "news_sources", "news_articles", "investment_themes", "companies",
    "company_financial_data", "stock_analyses", "agent_reports",
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS news_sources (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    website_url TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
CREATE TABLE IF NOT EXISTS news_articles (
    id INTEGER PRIMARY KEY,
    source_id INTEGER NOT NULL REFERENCES news_sources(id),
    title TEXT NOT NULL,
    url TEXT NOT NULL UNIQUE,
    summary TEXT,
    published_at TEXT,
    retrieved_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
CREATE TABLE IF NOT EXISTS investment_themes (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    supporting_article_id INTEGER REFERENCES news_articles(id),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
CREATE TABLE IF NOT EXISTS companies (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    ticker TEXT NOT NULL,
    exchange TEXT NOT NULL,
    website_url TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE(ticker, exchange)
);
CREATE TABLE IF NOT EXISTS company_financial_data (
    id INTEGER PRIMARY KEY,
    company_id INTEGER NOT NULL REFERENCES companies(id),
    metric TEXT NOT NULL,
    value REAL NOT NULL,
    unit TEXT NOT NULL,
    currency TEXT,
    period TEXT NOT NULL,
    source_url TEXT NOT NULL,
    filed_at TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
CREATE TABLE IF NOT EXISTS stock_analyses (
    id INTEGER PRIMARY KEY,
    company_id INTEGER NOT NULL REFERENCES companies(id),
    theme_id INTEGER REFERENCES investment_themes(id),
    analysis TEXT NOT NULL,
    valuation TEXT,
    risks TEXT,
    rating INTEGER CHECK (rating BETWEEN 0 AND 100),
    source_url TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
CREATE TABLE IF NOT EXISTS agent_reports (
    id INTEGER PRIMARY KEY,
    agent_name TEXT NOT NULL,
    report TEXT NOT NULL,
    theme_id INTEGER REFERENCES investment_themes(id),
    company_id INTEGER REFERENCES companies(id),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
"""
