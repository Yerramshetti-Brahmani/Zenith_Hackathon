"""Phase 6: Streamlit demo app — Saffron Voice-of-Store command centre.

Run from the project root:
    .venv\\Scripts\\python.exe -m streamlit run FULL_CODE\\app.py

Reads only pack data plus our generated outputs (no training at demo time):
data/*.csv, submission/R5_predictions.csv, submission/R5_emerging_flags.csv,
FULL_CODE/output/routing.csv, FULL_CODE/output/briefs/*.md
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from store_resolver import build_store_tables, locality_of, resolve_store_ids  # noqa: E402

st.set_page_config(page_title="Saffron Voice-of-Store", layout="wide")


@st.cache_data(show_spinner=False)
def load():
    fb = pd.read_csv(ROOT / "data" / "feedback.csv", dtype=str,
                     keep_default_na=False)
    stores = pd.read_csv(ROOT / "data" / "store_master.csv", dtype=str,
                         keep_default_na=False)
    cal = pd.read_csv(ROOT / "data" / "week_calendar.csv", dtype=str,
                      keep_default_na=False)
    tax = pd.read_csv(ROOT / "data" / "issue_taxonomy.csv", dtype=str,
                      keep_default_na=False)
    pred = pd.read_csv(ROOT / "submission" / "R5_predictions.csv", dtype=str,
                       keep_default_na=False)
    flags = pd.read_csv(ROOT / "submission" / "R5_emerging_flags.csv", dtype=str,
                        keep_default_na=False)
    routing = pd.read_csv(ROOT / "FULL_CODE" / "output" / "routing.csv",
                           dtype=str, keep_default_na=False)
    res = resolve_store_ids(fb, build_store_tables(stores))
    res["created_at"] = pd.to_datetime(res.created_at)
    monday = res.created_at - pd.to_timedelta(res.created_at.dt.day_of_week,
                                              unit="D")
    res["week_start"] = monday.dt.strftime("%Y-%m-%d")
    m = res.merge(pred, on="feedback_id", how="left")
    m = m.merge(stores[["store_id", "region", "store_name"]],
                left_on="store_id_eff", right_on="store_id", how="left")
    m["sev_w"] = m.severity.map({"low": 1, "medium": 2, "high": 3, "critical": 4})
    return fb, stores, cal, tax, pred, flags, routing, m


fb, stores, cal, tax, pred, flags, routing, m = load()
owner = dict(zip(tax.issue_type_id, tax.owner_function))
tname = dict(zip(tax.issue_type_id, tax.issue_type))
weeks = list(cal.week_start)
page = st.sidebar.radio("View", ["Executive dashboard", "Early warning centre",
                                 "Regional brief", "Action router"])

if page == "Executive dashboard":
    st.title("Saffron Voice-of-Store — executive dashboard")
    wk = st.selectbox("Week", weeks, index=len(weeks) - 1)
    rows = m[m.week_start == wk]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Feedback records (week)", len(rows))
    c2.metric("Actionable issues (week)",
              int((rows.actionable == "1").sum()))
    c3.metric("High/critical (week)",
              int(rows.severity.isin(["high", "critical"]).sum()))
    c4.metric("Emerging flags (week)",
              int((flags.as_of_week_start == wk).sum()))
    st.subheader("Severity-weighted issue volume by region")
    piv = (rows[rows.actionable == "1"]
           .groupby(["region", "issue_type_id"]).sev_w.sum()
           .unstack(fill_value=0))
    st.dataframe(piv, use_container_width=True)
    st.subheader("Weekly actionable volume (chain)")
    trend = (m[m.actionable == "1"].groupby("week_start").size()
             .reindex(weeks, fill_value=0))
    st.line_chart(trend)

elif page == "Early warning centre":
    st.title("Early warning centre")
    wk = st.selectbox("Week", sorted(set(flags.as_of_week_start)),
                      index=len(set(flags.as_of_week_start)) - 1)
    sel = flags[flags.as_of_week_start == wk]
    st.caption(f"{len(sel)} flags raised for this week (budget ≤3/week).")
    for r in sel.itertuples():
        store = stores[stores.store_id == r.store_id].iloc[0]
        st.error(f"**{tname.get(r.issue_type_id, r.issue_type_id)}** at "
                 f"{store.store_name} ({store.region}) — confidence "
                 f"{r.confidence}. Owner: "
                 f"{owner.get(r.issue_type_id, '?')}")
        ids = [i for i in r.evidence_feedback_ids.split(";") if i]
        ev = fb[fb.feedback_id.isin(ids)]
        st.dataframe(ev[["feedback_id", "channel", "created_at", "text"]]
                     .head(6), use_container_width=True)

elif page == "Regional brief":
    st.title("Regional weekly brief")
    regions = sorted(stores.region.unique())
    region = st.selectbox("Region", regions)
    wk = st.selectbox("Week", weeks, index=len(weeks) - 1)
    md = (ROOT / "FULL_CODE" / "output" / "briefs"
          / f"{wk}_{region}.md")
    st.markdown(md.read_text(encoding="utf-8") if md.exists()
                else "Brief not generated for this week; run FULL_CODE/briefs.py.")

else:
    st.title("Action router")
    sev = st.selectbox("Severity", ["critical", "high", "medium", "low"])
    wk = st.selectbox("Week", weeks, index=len(weeks) - 1)
    rows = m[(m.week_start == wk) & (m.severity == sev) & (m.actionable == "1")]
    counts = (rows.groupby("issue_type_id")
              .agg(n=("feedback_id", "size"),
                   stores=("store_name", lambda s: s.dropna().nunique()))
              .reset_index().sort_values("n", ascending=False))
    counts.insert(1, "issue", counts.issue_type_id.map(tname))
    counts["owner"] = counts.issue_type_id.map(owner)
    st.dataframe(counts, use_container_width=True)
    st.caption("Escalation rule: critical same-day, high 24h, medium weekly "
               "queue, low routine batch; policy floors keep safety/allergen/"
               "hygiene/misconduct classes at high or above.")
