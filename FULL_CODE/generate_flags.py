"""Generate submission/R5_emerging_flags.csv and submission/detector_cmd.txt.

Runs the same detect_week() core that FULL_CODE/detect.py exposes, once per
calendar week that has feedback, so the submitted flags are exactly what the
detector command produces week by week.
"""
from pathlib import Path

import pandas as pd

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from detect import TOP_K, detect_week, train_all  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    res, cal = train_all(ROOT / "data")
    rows = []
    for wk_start in cal.week_start:
        sub = res[res.week_start == wk_start]
        if sub.empty:
            continue
        # No cross-week state: each week's flags are computed exactly as the
        # detector command would compute them in isolation (jury reproducibility).
        flags, _ = detect_week(res, cal, wk_start, top_k=TOP_K)
        rows.extend(flags)
    out = pd.DataFrame(rows, columns=["as_of_week_start", "store_id",
                                      "issue_type_id", "confidence",
                                      "evidence_feedback_ids"])
    out.to_csv(ROOT / "submission" / "R5_emerging_flags.csv", index=False)
    cmd = "python FULL_CODE/detect.py --feedback {feedback} --as-of {asof} --out {out}\n"
    (ROOT / "submission" / "detector_cmd.txt").write_text(cmd, encoding="utf-8")
    print("flags:", len(out), "weeks:", out.as_of_week_start.nunique())


if __name__ == "__main__":
    main()
