"""Phase 6: Streamlit demo app — Saffron Voice-of-Store command centre.

Local run (pack data present):
    .venv\\Scripts\\python.exe -m streamlit run FULL_CODE\\app.py
Streamlit Cloud run (no data/ folder in the clone): the app automatically falls
back to the committed FULL_CODE/demo/ bundle (aggregates + cited evidence rows
+ master files + flags), so the deployment needs nothing from the pack.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
FC = ROOT / "FULL_CODE"
DATA = ROOT / "data"
DEMO = FC / "demo"

st.set_page_config(page_title="Saffron Voice-of-Store", layout="wide")


@st.cache_data(show_spinner=False)
def load():
    full = DATA.exists()
    base = DATA if full else DEMO
    stores = pd.read_csv(base / "store_master.csv" if full else base / "stores.csv",
                         dtype=str, keep_default_na=False)
    cal = pd.read_csv(base / "week_calendar.csv", dtype=str, keep_default_na=False)
    tax = pd.read_csv(base / "issue_taxonomy.csv", dtype=str, keep_default_na=False)
    flags = pd.read_csv(ROOT / "submission" / "R5_emerging_flags.csv"
                        if full else base / "flags.csv",
                        dtype=str, keep_default_na=False)
    routing = pd.read_csv(FC / "output" / "routing.csv", dtype=str,
                          keep_default_na=False)
    if full:
        import sys
        sys.path.insert(0, str(FC))
        from pipeline import load_pack, prep
        from store_resolver import build_store_tables, resolve_store_ids
        fb, lab, taxx, st_, cal_ = load_pack(DATA)
        res = prep(fb, st_, cal_)
        pred = pd.read_csv(ROOT / "submission" / "R5_predictions.csv", dtype=str,
                           keep_default_na=False)
        m = res.merge(pred, on="feedback_id", how="left")
        m = m.merge(stores[["store_id", "region", "store_name"]],
                    left_on="store_id_eff", right_on="store_id", how="left")
        m["sev_w"] = m.severity.map({"low": 1, "medium": 2, "high": 3, "critical": 4})
        agg = (m.groupby(["week_start", "region", "issue_type_id", "severity",
                          "actionable"]).size().rename("n").reset_index())
        stn = (m.groupby(["week_start", "region", "issue_type_id"])
               .agg(stores_n=("store_name", lambda s: s.dropna().nunique()))
               .reset_index())
        ev = fb
    else:
        agg = pd.read_csv(DEMO / "weekly_agg.csv", dtype=str, keep_default_na=False)
        agg["n"] = agg.n.astype(int)
        stn = pd.read_csv(DEMO / "weekly_stores.csv", dtype=str, keep_default_na=False)
        stn["stores_n"] = stn.stores_n.astype(int)
        ev = pd.read_csv(DEMO / "evidence.csv", dtype=str, keep_default_na=False)
        fb = ev
    return full, stores, cal, tax, flags, routing, agg, stn, ev


FULL, stores, cal, tax, flags, routing, agg, stn, ev = load()
owner = dict(zip(tax.issue_type_id, tax.owner_function))
tname = dict(zip(tax.issue_type_id, tax.issue_type))
SEV_W = {"low": 1, "medium": 2, "high": 3, "critical": 4}
weeks = list(cal.week_start)
page = st.sidebar.radio("View", ["Executive dashboard", "Early warning centre",
                                 "Regional brief", "Action router"])

if page == "Executive dashboard":
    st.title("Saffron Voice-of-Store — executive dashboard")
    wk = st.selectbox("Week", weeks, index=len(weeks) - 1)
    a = agg[agg.week_start == wk]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Feedback records (week)", int(a.n.sum()))
    c2.metric("Actionable issues (week)", int(a[a.actionable == "1"].n.sum()))
    c3.metric("High/critical (week)",
              int(a[a.severity.isin(["high", "critical"])].n.sum()))
    c4.metric("Emerging flags (week)",
              int((flags.as_of_week_start == wk).sum()))
    st.subheader("Severity-weighted issue volume by region")
    a2 = a[a.actionable == "1"].copy()
    a2["w"] = a2.n * a2.severity.map(SEV_W).fillna(1)
    piv = a2.groupby(["region", "issue_type_id"]).w.sum().unstack(fill_value=0)
    st.dataframe(piv, use_container_width=True)
    st.subheader("Weekly actionable volume (chain)")
    trend = (agg[(agg.actionable == "1")].groupby("week_start").n.sum()
             .reindex(weeks, fill_value=0))
    st.line_chart(trend)

elif page == "Early warning centre":
    st.title("Early warning centre")
    wk = st.selectbox("Week", sorted(set(flags.as_of_week_start)),
                      index=len(set(flags.as_of_week_start)) - 1)
    sel = flags[flags.as_of_week_start == wk]
    st.caption(f"{len(sel)} flags raised for this week (budget ≤3/week).")
    for r in sel.itertuples():
        store = stores[stores.store_id == r.store_id]
        sname = store.iloc[0].store_name if len(store) else r.store_id
        region = store.iloc[0].region if len(store) else "?"
        st.error(f"**{tname.get(r.issue_type_id, r.issue_type_id)}** at {sname} "
                 f"({region}) — confidence {r.confidence}. Owner: "
                 f"{owner.get(r.issue_type_id, '?')}")
        ids = [i for i in str(r.evidence_feedback_ids).split(";") if i]
        rows = ev[ev.feedback_id.isin(ids)]
        st.dataframe(rows[["feedback_id", "channel", "created_at", "text"]].head(6),
                     use_container_width=True)

elif page == "Regional brief":
    st.title("Regional weekly brief")
    regions = sorted(stores.region.unique())
    region = st.selectbox("Region", regions)
    wk = st.selectbox("Week", weeks, index=len(weeks) - 1)
    md = FC / "output" / "briefs" / f"{wk}_{region}.md"
    st.markdown(md.read_text(encoding="utf-8") if md.exists()
                else "Brief not generated for this week; run FULL_CODE/briefs.py.")

else:
    st.title("Action router")
    sev = st.selectbox("Severity", ["critical", "high", "medium", "low"])
    wk = st.selectbox("Week", weeks, index=len(weeks) - 1)
    a = agg[(agg.week_start == wk) & (agg.severity == sev)
            & (agg.actionable == "1")]
    stn_w = stn[stn.week_start == wk]
    counts = (a.groupby("issue_type_id").n.sum().rename("n").reset_index())
    counts = counts.merge(
        stn_w.groupby("issue_type_id").stores_n.max().reset_index(),
        on="issue_type_id", how="left").sort_values("n", ascending=False)
    counts.insert(1, "issue", counts.issue_type_id.map(tname))
    counts["owner"] = counts.issue_type_id.map(owner)
    st.dataframe(counts, use_container_width=True)
    st.caption("Escalation rule: critical same-day, high 24h, medium weekly "
               "queue, low routine batch; policy floors keep safety/allergen/"
               "hygiene/misconduct classes at high or above.")
