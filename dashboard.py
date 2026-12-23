"""Local dashboard for versioned news assessments."""

import math

import streamlit as st

from research_system.config import DATABASE_PATH
from research_system.database.assessments import assessed_articles
from research_system.database.initialize import initialize_database
from research_system.database.repository import latest_news_run, record_counts
from research_system.news.sectors import SECTORS
from research_system.news.themes import THEMES

st.set_page_config(page_title="Investment Research", layout="wide")
st.title("Investment Research Dashboard")
try:
    initialize_database()
    counts = record_counts()
    articles = assessed_articles()
    last_run = latest_news_run()
except Exception as error:
    st.error(f"Could not open the research database: {error}")
    st.stop()

st.caption(str(DATABASE_PATH))
assessed = [a for a in articles if a["assessment"]]
left, middle, right = st.columns(3)
left.metric("Collected articles", counts["news_articles"])
middle.metric("Assessed articles", len(assessed))
right.metric("Sources", counts["news_sources"])
st.caption("Scores are provisional research aids. Interpretation confidence is independent of source quality.")
sector = st.selectbox("Sector", ["All sectors", "Unclassified", *SECTORS])
theme = st.selectbox("Theme", ["All themes", *THEMES])
visible = []
def display_band(low, high):
    return f"{max(1, math.ceil(low / 10))}–{max(1, math.ceil(high / 10))}" if low != high else str(max(1, math.ceil(low / 10)))


for article in assessed:
    a = article["assessment"]
    sectors = [a["primary_sector"], *a["secondary_sectors"]]
    if sector == "Unclassified" and a["primary_sector"]:
        continue
    if sector not in ("All sectors", "Unclassified") and sector not in sectors:
        continue
    if theme != "All themes" and theme not in a["themes"]:
        continue
    visible.append({"Headline": article["title"], "Original link": article["url"], "Source": article["publisher"],
                    "Published": article["published_at"] or "Unknown", "Collected": article["retrieved_at"],
                    "Sector": a["primary_sector"] or "Unclassified", "Themes": ", ".join(a["themes"]),
                    "Event": a["primary_event"] or "Other", "Impact": a["impact"]["outcome"],
                    "Economic relevance": f'{a["economic_min"]}–{a["economic_max"]}',
                    "Research priority /100": f'{a["score_min"]}–{a["score_max"]}',
                    "Priority /10": display_band(a["score_min"], a["score_max"]),
                    "Confidence": a["interpretation_confidence"], "Assessment": a["completeness"]})
st.subheader("Latest research")
if visible:
    st.dataframe(visible, hide_index=True, width="stretch",
                 column_config={"Original link": st.column_config.LinkColumn("Original link")})
else:
    st.info("No matching assessed articles.")

if assessed:
    with st.expander("Assessment details"):
        by_id = {a["id"]: a for a in assessed}
        selected = st.selectbox("Article", list(by_id), format_func=lambda i: by_id[i]["title"])
        result = by_id[selected]["assessment"]
        st.write("Dates and freshness")
        st.json({k: result.get(k) for k in ("event_date", "freshness_date", "date_provenance", "as_of")})
        st.write("Scoring components")
        st.json(result["components"])
        st.write("Filing interpretation")
        st.json(result.get("filing"))
        st.write("Potential effects and limitations")
        st.json(result["impact"])
        st.write("Matched evidence")
        st.json(result["evidence"])

with st.expander("Sector coverage", expanded=True):
    coverage = {s: 0 for s in SECTORS}
    for article in assessed:
        a = article["assessment"]
        for name in set([a["primary_sector"], *a["secondary_sectors"]]):
            if name in coverage:
                coverage[name] += 1
    st.dataframe([{"Sector": name, "Articles": count} for name, count in coverage.items()],
                 hide_index=True, width="stretch")
    st.caption("Counts include secondary sectors and do not establish global coverage.")
with st.expander("Latest feed run"):
    if last_run:
        for feed in last_run["feeds"]:
            st.write(f'{feed["name"]} · {feed["status"]} · {feed["saved"]} saved')
            if feed.get("error"):
                st.error(feed["error"])
    else:
        st.info("No collection runs yet.")

with st.expander("Phase 3.3B development preview"):
    from research_system.news.v33.preview import preview

    development = preview()
    st.caption("Development diagnostics only. These are not independently validated results.")
    if development:
        st.dataframe([{"Headline": row["title"], "Original link": row["url"],
                       "Decision": row["result"]["relevance_decision"],
                       "Event": row["result"]["primary_event"] or "Unclassified",
                       "Sector candidate": row["result"]["primary_sector"] or "Unclassified",
                       "Impact": row["result"]["impact"],
                       "Economic relevance range": str(row["result"]["scoring"]["economic_relevance"]["min"]) + "–" + str(row["result"]["scoring"]["economic_relevance"]["max"]),
                       "Research priority /10": display_band(row["result"]["scoring"]["research_priority"]["min"], row["result"]["scoring"]["research_priority"]["max"]),
                       "Interpretation confidence": row["result"]["interpretation_confidence"],
                       "Assessment date": row["as_of"]} for row in development],
                     hide_index=True, width="stretch",
                     column_config={"Original link": st.column_config.LinkColumn("Original link")})
        selected_dev = st.selectbox("Development assessment", [r["id"] for r in development],
            format_func=lambda i: next(r["title"] for r in development if r["id"] == i))
        st.json(next(r["result"] for r in development if r["id"] == selected_dev))
    else:
        st.info("No assessments for the current development configuration.")
