"""Standalone read-only Phase 3.3C preview. Run with streamlit run dashboard_phase_3_3c.py."""
import json
from contextlib import closing
import streamlit as st
from research_system.config import DATABASE_PATH
from research_system.news.v33.scope import load_scope
from research_system.news.v33c.fingerprint import build_id
from research_system.validation.preservation import readonly

st.set_page_config(page_title="Phase 3.3C development",layout="wide")
st.title("Phase 3.3C development preview")
st.caption("Separate development results. Independent validation has not passed.")
scope = load_scope()
ids = sorted(scope)
marks = ",".join("?" for _ in ids)
try:
    with closing(readonly(DATABASE_PATH)) as db:
        rows = db.execute(f"""SELECT a.id,a.title,a.url,c.as_of,c.result_json
            FROM contextual_assessments c JOIN news_articles a ON a.id=c.article_id
            WHERE c.build_id=? AND a.id IN ({marks}) ORDER BY c.as_of DESC,a.id""",
            [build_id(),*ids]).fetchall()
except Exception as error:
    st.error(f"Could not read development results: {error}")
    st.stop()
seen = set()
records = []
for aid,title,url,as_of,body in rows:
    if aid not in seen:
        seen.add(aid)
        records.append((aid,title,url,as_of,json.loads(body)))
st.metric("Development assessments",len(records))
if records:
    st.dataframe([{"Headline":title,"Impact":r["impact"],"Decision":r["relevance_decision"],
                   "Economic relevance range":str(r["scoring"]["economic_relevance"]["min"])+"–"+str(r["scoring"]["economic_relevance"]["max"]),
                   "Research priority range":str(r["scoring"]["research_priority"]["min"])+"–"+str(r["scoring"]["research_priority"]["max"]),
                   "Confidence":r["interpretation_confidence"]} for _,title,_,_,r in records],hide_index=True)
    selected=st.selectbox("Assessment",[r[0] for r in records],format_func=lambda i:next(r[1] for r in records if r[0]==i))
    row=next(r for r in records if r[0]==selected)
    st.link_button("Original article",row[2])
    st.json(row[4])
else:
    st.info("No assessments for this build.")
