# Experiment log — R5 Voice-of-Store Engine

Every change that affects `submission/` gets a row here, with the evaluate.py
numbers recorded against the public training labels (`data/feedback_labels_train.csv`),
which include the public worked incident (IT17 at ST-D69EG).

| # | Change | classification | lead | primary | Notes |
|---|--------|----------------|------|---------|-------|
| 0 | Pack sample submission (format only) | — | — | — | Never scored; replaced immediately by baseline output |
| 1 | Pack baseline (`baseline/baseline.py` output) | 0.5791 (macro-F1 type 0.5590, sev weighted-F1 0.4475, actionable F1 0.7507) | 0.3333 (flag week 2026-05-18, same as naive; 2.08 flags/wk, 27 valid, 0 rejected, flag precision 0.037) | 0.4808 | Matches pack's stated ≈0.48; precision statement 68.2% / 76.8% actionable |
