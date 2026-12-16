# Experiment log — R5 Voice-of-Store Engine

Every change that affects `submission/` gets a row here, with the evaluate.py
numbers recorded against the public training labels (`data/feedback_labels_train.csv`),
which include the public worked incident (IT17 at ST-D69EG).

| # | Change | classification | lead | primary | Notes |
|---|--------|----------------|------|---------|-------|
| 0 | Pack sample submission (format only) | — | — | — | Never scored; replaced immediately by baseline output |
| 1 | Pack baseline (`baseline/baseline.py` output) | 0.5791 (macro-F1 type 0.5590, sev weighted-F1 0.4475, actionable F1 0.7507) | 0.3333 (flag week 2026-05-18, same as naive; 2.08 flags/wk, 27 valid, 0 rejected, flag precision 0.037) | 0.4808 | Matches pack's stated ≈0.48; precision statement 68.2% / 76.8% actionable |
| 2 | Own pipeline (`FULL_CODE/pipeline.py`): LR on word(1-2)+char(3-5) TF-IDF + channel one-hot, taxonomy examples seeded at weight 1 (labels weight 3), duplicate-text propagation; severity = per-type label mode + policy floor + critical/repeat cue rules; actionable = NI→0, routability rule + LR score | 0.9002 (macro-F1 type 1.0000 in-sample, sev weighted-F1 0.7363, actionable F1 0.8647) | 0.3333 (baseline flags unchanged; some may now fail evidence check (d)) | 0.6735 | Time-split validation (train weeks 1-7, validate 8-13, n=1475): type macro-F1 0.8364, sev wF1 0.6894, act F1 0.8414, composite 0.8009. Precision statement 76.2% / 85.8%. Flags replaced in Phase 4 |
