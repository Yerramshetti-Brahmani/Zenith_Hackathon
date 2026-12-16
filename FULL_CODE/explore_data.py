"""Phase 1: quick data reconnaissance for the R5 Voice-of-Store Engine.

Writes FULL_CODE/FINDINGS.md and prints a compact summary to stdout.
Reads every input relative to the project root (pack layout assumed).
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = Path(__file__).resolve().parent / "FINDINGS.md"

fb = pd.read_csv(DATA / "feedback.csv", dtype=str, keep_default_na=False)
lab = pd.read_csv(DATA / "feedback_labels_train.csv", dtype=str, keep_default_na=False)
tax = pd.read_csv(DATA / "issue_taxonomy.csv", dtype=str, keep_default_na=False)
stores = pd.read_csv(DATA / "store_master.csv", dtype=str, keep_default_na=False)
cal = pd.read_csv(DATA / "week_calendar.csv", dtype=str, keep_default_na=False)
inc = pd.read_csv(DATA / "emerging_incidents_train.csv", dtype=str, keep_default_na=False)

L: list[str] = ["# Phase 1 data findings", ""]

fb["created_at"] = pd.to_datetime(fb["created_at"])
lab_j = lab.merge(fb, on="feedback_id", how="left")

def sec(t: str) -> None:
    L.extend([f"## {t}", ""])

sec("Stream basics")
L += [
    f"- rows: {len(fb)}; unique feedback_id: {fb.feedback_id.nunique()}",
    f"- date range: {fb.created_at.min()} .. {fb.created_at.max()}",
    f"- channel counts: {fb.channel.value_counts().to_dict()}",
    f"- rating filled only for: {sorted(fb[fb.rating != ''].channel.unique())}",
]

sec("Missing store_id")
ms = fb.assign(missing=fb.store_id == "").groupby("channel").missing.agg(["sum", "count"])
ms["pct"] = (ms["sum"] / ms["count"] * 100).round(1)
L += [f"- by channel: {ms.to_dict('index')}"]
L += [f"- overall missing: {(fb.store_id == '').mean()*100:.1f}%"]
unknown = set(fb[fb.store_id != ""].store_id) - set(stores.store_id)
L += [f"- store_ids not in master: {len(unknown)}"]

sec("Locality naming potential")
# does text mention a store locality/name when store_id is blank?
names = stores.assign(
    loc=stores.store_name.str.replace(r"^Saffron (Hyper|Market|Express)\\s*", "", regex=True),
    full=stores.store_name.str.lower(),
)
blank = fb[fb.store_id == ""].copy()
blank["low"] = blank.text.str.lower()
hits = 0
for _, r in names.iterrows():
    pat = r["loc"].lower().split()[0]
    hits += int(blank.low.str.contains(pat, regex=False).sum())
L += [
    f"- blank-store records containing some locality-like token (loose upper bound): {hits} of {len(blank)}",
]

sec("Labelled sample composition")
vc = lab_j.issue_type_id.value_counts()
L += [
    f"- labelled rows: {len(lab)}; joined rows found in stream: {lab_j.text.notna().sum()}",
    f"- issue types present: {lab.issue_type_id.nunique()} of 33",
    f"- severity counts: {lab.severity.value_counts().to_dict()}",
    f"- actionable counts: {lab.actionable.value_counts().to_dict()}",
    f"- labelled rows per week: {lab_j.groupby(lab_j.created_at.dt.to_period('W')).size().to_dict()}",
]
L += ["- per-type label counts (top/bottom):"]
for t, n in vc.head(8).items():
    L.append(f"  - {t}: {n}")
for t, n in vc.tail(8).items():
    L.append(f"  - {t}: {n}")

sec("Actionable/severity by category (train)")
g = lab_j.assign(a=lab_j.actionable.astype(int)).groupby("issue_type_id").agg(
    n=("a", "size"), act=("a", "mean"), sev=("severity", lambda s: s.value_counts().to_dict()))
L += [f"- {row.Index}: n={row.n}, actionable={row.act:.2f}, severity={row.sev}" for row in g.itertuples()]

sec("Duplicate texts")
dup = fb[fb.text.duplicated(keep=False)]
L += [
    f"- duplicated text rows: {len(dup)}; unique duplicated texts: {dup.text.nunique()}",
    f"- labelled duplicated texts with conflicting issue types: "
    f"{lab_j[lab_j.text.duplicated(keep=False)].groupby('text').issue_type_id.nunique().gt(1).sum()}",
]

sec("Text shape by channel")
for ch, sub in fb.groupby("channel"):
    lens = sub.text.str.len()
    L += [f"- {ch}: mean len {lens.mean():.0f}, p5 {lens.quantile(.05):.0f}, p95 {lens.quantile(.95):.0f}"]

sec("Stores and volume")
st = stores.merge(fb.groupby("store_id").size().rename("n").reset_index(), on="store_id", how="left")
L += [f"- per-format feedback volume (mean/median): "
      f"{st.groupby('format').n.agg(['mean','median']).round(0).to_dict('index')}"]
L += [f"- footfall range: {stores.avg_weekly_footfall.astype(int).min()}..{stores.avg_weekly_footfall.astype(int).max()}"]

sec("Worked incident (public)")
L += [f"- {inc.to_dict('records')}"]
sub = fb[(fb.store_id == inc.store_ids[0]) & (fb.created_at >= "2026-04-01")]
L += [f"- records at that store after 2026-04-01: {len(sub)}"]

sec("Taxonomy examples column")
L += [f"- types with examples text: {(tax.examples.str.len() > 3).sum()} of {len(tax)}"]

OUT.write_text("\n".join(L), encoding="utf-8")
print(f"wrote {OUT} ({len(L)} lines)")
print("channel counts:", fb.channel.value_counts().to_dict())
print("missing store_id overall %:", round((fb.store_id == '').mean()*100, 1))
print("severity counts:", lab.severity.value_counts().to_dict())
print("actionable counts:", lab.actionable.value_counts().to_dict())
