# Investment research system

## Goal

Build a local Python research assistant that turns sourced news into ideas for further investigation. It never places trades or connects to a brokerage. Ratings are research priorities, not investment advice or forecasts.

## How it will work

A daily coordinator runs five separate Python modules in order. An “agent” here means a program component with a specific job. The first version uses transparent rules and templates, so it needs no paid AI service. Optional language-model assistance can be considered later with approval.

1. **News researcher** collects permitted feeds and official releases, removes duplicates, and records the title, URL, publisher, publication time and retrieval time. Unknown publication times remain unknown.
2. **Opportunity detector** groups events into themes and records the possible positive and negative effects on industries, with links to supporting events.
3. **Stock discovery** matches themes to listed companies using a maintained company universe. Each match records its exchange, ticker, evidence and direct or indirect exposure. Start with US listings, then expand market by market as reliable sources become available. Coverage is explicitly reported.
4. **Equity analyst** assembles business descriptions and reported financial data, calculates metrics where inputs exist, and documents valuation assumptions. Missing figures are marked unavailable. Comparable multiples require consistent periods and comparable peers. Discounted cash flow (DCF) is calculated only with sufficient inputs and explicit assumptions, with sensitivity ranges.
5. **Independent reviewer** checks evidence, freshness, calculations and assumptions. It flags or rejects weak ideas. This is a separate review step, not a guarantee of independence or correctness.

The coordinator saves each stage in SQLite, records run status and produces a dated report. A local dashboard displays reports, source links, timestamps and rejected ideas. Windows Task Scheduler can run the same coordinator daily while the computer is available.

## Data and evidence

- Start with official releases and permitted publisher RSS feeds. Check each source’s terms and access limits before adding it. Store short summaries and links, avoiding unnecessary full article copies.
- Use SEC public EDGAR submissions and financial facts for eligible US filers. Some foreign issuers file with the SEC, but global coverage is incomplete. Follow SEC access guidance and identify requests as required. [SEC data APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) and [access guidance](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data).
- Add other exchanges and issuer reports through separate adapters after checking availability, permissions, currencies and reporting standards. Do not imply exhaustive global coverage.
- Store metric value, currency, unit, period, filing date, source URL and calculation method. Preserve restatements and distinguish reported facts from estimates. Save retrieval timestamps in UTC.
- Record price dates and sources separately. If reliable price or share-count data is unavailable, omit valuation multiples and explain why.

## Storage and report

SQLite is a file database included with typical Python installations. Tables will cover research runs, sources, news, themes, theme evidence, companies, exposures, financial facts, valuations, reviews and reports. Store links between records so conclusions can be traced back to evidence. [Python SQLite documentation](https://docs.python.org/3/library/sqlite3.html).

Each report includes developments, themes, beneficiary and adversely affected industries, companies, financial analysis, valuation, risks, a 0–100 research rating and a conclusion. A proposed rating rubric allocates 25 points to evidence, 25 to exposure, 20 to financial quality, 15 to valuation support and 15 to risk assessment. Missing data lowers confidence. Rejected or insufficient-data ideas remain visible and are not presented as validated opportunities. Scores are not probabilities of returns.

## Proposed components

| Component | Purpose |
|---|---|
| Python | Runs the application. Check the existing installation first. |
| sqlite3 | Stores data locally through Python’s standard library. |
| Streamlit | Displays the local dashboard. [Installation guide](https://docs.streamlit.io/get-started/installation). |
| HTTP and feed libraries | Retrieve permitted data and parse feeds. Select and pin versions during implementation. |
| pytest | Checks calculations and behavior using saved example data. |
| Windows Task Scheduler | Runs the daily job on this computer after the user chooses a time. |

Use a project-specific virtual environment to keep dependencies separate. No installation, paid service or subscription is required for this planning phase. Explain any proposed installations before performing them. Ask for approval before purchases, paid API subscriptions or paid services.

## Suggested project layout

```text
research_system/
  agents/             # Five research modules
  providers/          # Source-specific data collection
  storage/            # Database and data access
  analysis/           # Financial calculations and scoring
  pipeline.py         # Coordinates a research run
  dashboard.py        # Local dashboard
tests/                # Automated checks and fixed sample inputs
data/                 # Local database and cached inputs
reports/              # Dated report exports
```

## Development stages

1. **Foundation:** Explain and check installations, create the virtual environment, database schema and a small test suite. Deliver a command that verifies the setup.
2. **News:** Add a small set of official or permitted feeds, deduplication, timestamps and citations. Verify real sample entries and handle unavailable sources.
3. **Themes and discovery:** Implement explainable theme rules and a small sourced US company universe. Show evidence and coverage limitations.
4. **Financial analysis:** Import filings, validate units and periods, calculate growth, margins, free cash flow and debt where possible. Add valuation only when inputs support it. Test against known examples.
5. **Review and reporting:** Add independent checks, scoring, rejection reasons and dated reports. Test missing and contradictory data.
6. **Dashboard and scheduling:** Add the local dashboard and a documented daily Windows task. Test a full run and explain how to start, stop and inspect it.
7. **Expansion:** Add markets and sources gradually, verifying coverage and data quality. Consider optional AI assistance only after explaining costs and obtaining approval where required.

## Reliability and boundaries

Use retries with limits, respectful request pacing and cached responses where permitted. Log failures and show partial results with clear gaps. Treat external text as data. Test calculations with fixed examples, including negative cash flow and missing values. Never fabricate figures, silently substitute estimates for reported facts, or execute trades. Keep the dashboard local by default.

## Current status

Architecture and development plan only. No software has been installed and no application has been built yet. The next stage is to check the existing Python installation and explain the proposed dependencies.
