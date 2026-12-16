"""Debug helper: print candidate metrics for one (store, type) pair per week."""
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import detect as D

res, cal = D.train_all(Path("data"))
S, T = sys.argv[1], sys.argv[2]
for ws in sorted(cal.week_start):
    wk = res[(res.week_start == ws) & (res.store_id_eff == S)]
    if wk.empty:
        continue
    conf_ids, cue_ids = [], []
    for r in wk.itertuples():
        t = str(r.pred_type)
        if r.pred_conf >= 0.35 and not t.startswith("NI"):
            if t == T:
                conf_ids.append(r.feedback_id)
        txt = r.text.lower()
        if T in D.CUES and t != T and any(c in txt for c in D.CUES[T]):
            cue_ids.append(r.feedback_id)
    prior = res[(res.week_start < ws) & (res.store_id_eff == S)]
    n = max(prior.week_start.nunique(), 1)
    pc = sum(1 for r in prior.itertuples()
             if r.pred_conf >= 0.35 and str(r.pred_type) == T)
    ptxt = [r.text.lower() for r in prior.itertuples() if str(r.pred_type) != T]
    pcu = sum(1 for x in ptxt if T in D.CUES and any(c in x for c in D.CUES[T]))
    c, cue = len(conf_ids), len(cue_ids)
    b = (pc + 0.5 * pcu) / n
    print(ws, "c", c, "cue", cue, "ev", len(set(conf_ids + cue_ids[:3])),
          "b", round(b, 2))
