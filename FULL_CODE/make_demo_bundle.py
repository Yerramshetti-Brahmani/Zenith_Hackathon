"""Build FULL_CODE/demo/: the small, committed bundle the Streamlit Cloud
deployment reads when the git-ignored pack data/ folder is absent.

Writes aggregates (weekly region x issue x severity x actionable), per-issue
store counts, weekly channel counts, weekly per-store aggregates, the feedback
rows cited as flag evidence, and copies of the tiny master files (stores,
calendar, taxonomy) plus our flags file. No raw pack bulk beyond the cited
evidence rows is committed.

Defaults rebuild the bundle from the real pack data and the real submission;
optional arguments let a demo run (e.g. the synthetic next-week pack in
data_demo/) write the same bundle without touching submission/.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from pipeline import load_pack, prep  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DEMO = Path(__file__).resolve().parent / "demo"


def main(data_dir: str | None = None, pred_path: str | None = None,
         flags_path: str | None = None, out_dir: str | None = None) -> None:
    data = Path(data_dir) if data_dir else ROOT / "data"
    pred_file = Path(pred_path) if pred_path else ROOT / "submission" / "R5_predictions.csv"
    flags_file = Path(flags_path) if flags_path else ROOT / "submission" / "R5_emerging_flags.csv"
    out_root = Path(out_dir) if out_dir else DEMO
    out_root.mkdir(parents=True, exist_ok=True)
    fb, lab, tax, st, cal = load_pack(data)
    pred = pd.read_csv(pred_file, dtype=str, keep_default_na=False)
    flags = pd.read_csv(flags_file, dtype=str, keep_default_na=False)
    res = prep(fb, st, cal)
    m = res.merge(pred, on="feedback_id", how="left")
    agg = (m.groupby(["week_start", "store_region", "issue_type_id",
                      "severity", "actionable"])
           .agg(n=("feedback_id", "size")).reset_index()
           .rename(columns={"store_region": "region"}))
    agg.to_csv(out_root / "weekly_agg.csv", index=False)
    stn = (m.groupby(["week_start", "store_region", "issue_type_id"])
           .agg(stores_n=("store_id_eff", lambda s: (s != "").sum()))
           .reset_index().rename(columns={"store_region": "region"}))
    stn.to_csv(out_root / "weekly_stores.csv", index=False)
    chan = (m.groupby(["week_start", "channel"]).size().rename("n")
            .reset_index())
    chan.to_csv(out_root / "weekly_channel.csv", index=False)
    sagg = (m[m.store_id_eff != ""]
            .groupby(["week_start", "store_id_eff", "issue_type_id",
                      "severity", "actionable"])
            .agg(n=("feedback_id", "size")).reset_index()
            .rename(columns={"store_id_eff": "store_id"}))
    sagg.to_csv(out_root / "weekly_store_agg.csv", index=False)
    ids = {i for cell in flags.evidence_feedback_ids for i in str(cell).split(";") if i}
    ev = fb[fb.feedback_id.isin(ids)]
    ev.to_csv(out_root / "evidence.csv", index=False)
    st.to_csv(out_root / "stores.csv", index=False)
    cal.to_csv(out_root / "week_calendar.csv", index=False)
    tax.to_csv(out_root / "issue_taxonomy.csv", index=False)
    flags.to_csv(out_root / "flags.csv", index=False)
    print("demo bundle:", {p.name: p.stat().st_size for p in out_root.glob("*.csv")})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=None)
    ap.add_argument("--pred", default=None)
    ap.add_argument("--flags", default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    main(a.data, a.pred, a.flags, a.out)
