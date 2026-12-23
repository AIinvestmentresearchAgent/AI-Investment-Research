# Investment Research Foundation

This local Python project collects public news, stores research in SQLite and displays it in a Streamlit dashboard. It does not generate financial figures or connect to a brokerage.

## Start the dashboard on Windows

Open PowerShell in this project folder and run

```powershell
.\.venv\Scripts\python.exe -m streamlit run dashboard.py
```

Your browser should open the dashboard. If it does not, open the local address printed in PowerShell. Press `Ctrl+C` in PowerShell to stop it.

## Initialize the database

The dashboard creates the database automatically. You can also initialize it manually with

```powershell
.\.venv\Scripts\python.exe -m research_system.database.initialize
```

The database lives at `data/research.db`. Repeating initialization preserves existing records. The dashboard starts empty until real research is added.

## Run the tests

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Tests use temporary databases. They do not add records to your research database.

## What the files do

- `research_system/config.py` finds the project and database locations.
- `research_system/database/connection.py` opens and closes database connections.
- `schema.py` defines the seven tables and their relationships.
- `initialize.py` creates the tables and records the database version.
- `repository.py` provides `save_record`, `get_record`, `list_records` and `record_counts`.
- `research_system/agents/` is reserved for future research agents.
- `dashboard.py` displays database status and records.
- `tests/` checks initialization and record handling.
- `requirements.txt` lists the four project packages already installed.
- `.gitignore` excludes the environment, database and temporary Python files from version control.

Financial records require a source URL, period and unit. Record only verified figures. Future agents can use the repository functions to save sourced research.

## Collect news

From PowerShell in the project folder, run

```powershell
.\.venv\Scripts\python.exe -m research_system.agents.news_researcher
```

This fetches each configured feed once, saves new articles and prints a summary. Repeating it skips matching URLs. Feed errors and warnings are saved in agent reports and shown in the dashboard. A failed source does not stop the others. No Windows scheduled task has been created yet.

Edit `research_system/news/sources.py` to add a documented public feed. `sectors.py` and `themes.py` hold the keyword lists. `classifier.py` assigns a primary sector, optional secondary sectors and themes, a possible impact and a 1–10 relevance score. These are rough keyword estimates that need human review. Unmatched articles remain unclassified.

`collector.py` reads RSS and Atom entries and keeps the source link and publication date when supplied. `deduplication.py` removes common tracking parameters for comparison while retaining the original link. `agents/news_researcher.py` coordinates collection. `database/migrations.py` adds classification fields to the existing database without deleting records.

## Phase 3.1 classification

Headline sector matches weigh four times a summary match. A sector needs a headline match or four distinct summary concepts. Alternatives within a concept count once. Themes and event relevance are evaluated separately. Event rules assign scores from 1 to 10, with higher scores for policy, macroeconomic and earnings signals. These scores are provisional and need human review.

Impact is positive, negative, neutral or uncertain. Most articles remain uncertain when the feed does not establish a directional mechanism. The dashboard shows matched terms, confidence and impact explanations. Confidence reflects rule evidence and is not a measured probability.

Schema version 3 adds assessment fields while retaining the original article and source information. The pre-migration backup is `data/research_pre_phase31.db`. The baseline and manual review are in `reports/phase_3_1_baseline.json` and `reports/phase_3_1_quality_review.md`.

After editing rules, refresh labels without fetching feeds using

```powershell
.\.venv\Scripts\python.exe -m research_system.agents.news_researcher --reclassify
```

In Phase 3.2 this command appends a versioned assessment. It leaves historical article fields unchanged. The dashboard shows sector counts and the latest feed outcomes. Coverage is currently concentrated in the US and Europe. The SEC company feeds include all matching 8-K filings, which are not necessarily earnings announcements.

## Phase 3.2

See [the implementation report](reports/phase_3_2_report.md), [scoring guide](docs/PHASE_3_2_SCORING.md), [validation procedure](docs/PHASE_3_2_VALIDATION.md) and [database recovery guide](docs/DATABASE_RECOVERY.md).

Economic Relevance, Research Priority Score and Interpretation Confidence are displayed separately. Missing information produces score ranges. Assessment history is stored separately from original articles. Independent human review is still required before validation can pass.
