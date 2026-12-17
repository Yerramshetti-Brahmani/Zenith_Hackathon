"""Build FULL_CODE/demo/: the small, committed bundle the Streamlit Cloud
deployment reads when the git-ignored pack data/ folder is absent.

Writes aggregates (weekly region x issue x severity x actionable), per-issue
store counts, the feedback rows cited as flag evidence, and copies of the
tiny master files (stores, calendar, taxonomy) plus our flags file. No raw
pack bulk beyond the cited evidence rows is committed.
"""
from pathlib import Path

import pandas as pd

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from pipeline import load_pack, prep  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DEMO = Path(__file__).resolve().parent / "demo"


def main() -> None:
    DEMO.mkdir(parents=True, exist_ok=True)
    fb, lab, tax, st, cal = load_pack(ROOT / "data")
    pred = pd.read_csv(ROOT / "submission" / "R5_predictions.csv", dtype=str,
                       keep_default_na=False)
    flags = pd.read_csv(ROOT / "submission" / "R5_emerging_flags.csv", dtype=str,
                        keep_default_na=False)
    res = prep(fb, st, cal)
    m = res.merge(pred, on="feedback_id", how="left")
    agg = (m.groupby(["week_start", "store_region", "issue_type_id",
                      "severity", "actionable"])
           .agg(n=("feedback_id", "size")).reset_index()
           .rename(columns={"store_region": "region"}))
    agg.to_csv(DEMO / "weekly_agg.csv", index=False)
    stn = (m.groupby(["week_start", "store_region", "issue_type_id"])
           .agg(stores_n=("store_id_eff", lambda s: (s != "").sum()))
           .reset_index().rename(columns={"store_region": "region"}))
    stn.to_csv(DEMO / "weekly_stores.csv", index=False)
    ids = {i for cell in flags.evidence_feedback_ids for i in str(cell).split(";") if i}
    ev = fb[fb.feedback_id.isin(ids)]
    ev.to_csv(DEMO / "evidence.csv", index=False)
    st.to_csv(DEMO / "stores.csv", index=False)
    cal.to_csv(DEMO / "week_calendar.csv", index=False)
    tax.to_csv(DEMO / "issue_taxonomy.csv", index=False)
    flags.to_csv(DEMO / "flags.csv", index=False)
    print("demo bundle:", {p.name: p.stat().st_size for p in DEMO.glob("*.csv")})


if __name__ == "__main__":
    main()
