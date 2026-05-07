import streamlit as st
import pandas as pd
import json
from database import Session, Document, init_db

st.set_page_config(page_title="PLS Document Ingestion", layout="wide")

st.title("PLS Solicitors — Document Ingestion Agent")
st.caption("AI-extracted data from conveyancing documents. All entries pending human review.")

init_db()
session = Session()
docs = session.query(Document).order_by(Document.created_at.desc()).all()
session.close()

if not docs:
    st.info("No documents processed yet. Drop a PDF into the uploads/ folder and start watcher.py.")
    st.stop()

# Build dataframe
rows = []
for d in docs:
    flags = json.loads(d.flags) if d.flags else []
    rows.append({
        "ID"         : d.id[:8],
        "Filename"   : d.filename,
        "Type"       : d.doc_type,
        "Client"     : d.client_name or "—",
        "Property"   : d.property_addr or "—",
        "Key Date"   : d.key_date or "—",
        "Confidence" : d.confidence,
        "Flags"      : ", ".join(flags) if flags else "None",
        "Status"     : d.status,
        "Processed"  : d.created_at.strftime("%Y-%m-%d %H:%M") if d.created_at else "—",
    })

df = pd.DataFrame(rows)

# Summary metrics
col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Documents", len(df))
col2.metric("Pending Review",  len(df[df["Status"] == "pending_review"]))
col3.metric("High Confidence", len(df[df["Confidence"] == "high"]))
col4.metric("Flagged",         len(df[df["Flags"] != "None"]))

st.divider()

# Filters
with st.expander("Filters", expanded=False):
    type_filter = st.multiselect("Document Type", options=df["Type"].unique())
    conf_filter = st.multiselect("Confidence",    options=df["Confidence"].unique())

filtered = df.copy()
if type_filter:
    filtered = filtered[filtered["Type"].isin(type_filter)]
if conf_filter:
    filtered = filtered[filtered["Confidence"].isin(conf_filter)]

# Colour-code confidence
def highlight_confidence(val):
    colours = {"high": "background-color: #d4edda",
                "medium": "background-color: #fff3cd",
                "low": "background-color: #f8d7da"}
    return colours.get(val, "")

st.dataframe(
    filtered.style.map(highlight_confidence, subset=["Confidence"]),
    use_container_width=True,
    hide_index=True
)

st.divider()
st.subheader("Raw Extract Viewer")
selected_id = st.selectbox("Select document ID", [r["ID"] for r in rows])
if selected_id:
    session = Session()
    match = session.query(Document).filter(Document.id.like(f"{selected_id}%")).first()
    session.close()
    if match:
        st.json(json.loads(match.raw_extract) if match.raw_extract.startswith("{") else {"raw": match.raw_extract})
        st.caption(f"SHA-256: {match.sha256} | Prompt version: {match.prompt_ver}")
