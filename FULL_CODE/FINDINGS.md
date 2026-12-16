# Phase 1 data findings

## Phase 2 addendum: store resolution results

- Blank-store rows: 10,999 (27.7% of stream). Staff notes always carry `store_id`.
- Resolver (`FULL_CODE/store_resolver.py`) recovers 3,652 of them (33.2%):
  full store name in text (841), unique locality mention (2,811).
- After resolution, 81.5% of all records have a known store; the remaining
  18.5% are genuinely store-less texts.
- Every locality in `store_master.csv` is unique to one store (no ambiguous
  localities), so unique-locality matching is sound and format hints are never
  needed.
- Case-insensitive scan of still-unresolved texts finds **zero** locality
  mentions anywhere, so exact matching already captures everything resolvable;
  fuzzy/typo matching would add nothing. Unresolved blank texts are order/app/
  payment style complaints or chain-level chatter (see samples), which the
  annotation guideline treats as routable via IT23-IT29 without a store.

## Stream basics

- rows: 39769; unique feedback_id: 39769
- date range: 2026-03-30 08:24:21 .. 2026-09-27 23:53:08
- channel counts: {'in_app': 13340, 'online_review': 9602, 'call_centre_ticket': 8480, 'staff_shift_note': 8347}
- rating filled only for: ['in_app', 'online_review']
## Missing store_id

- by channel: {'call_centre_ticket': {'sum': 1866, 'count': 8480, 'pct': 22.0}, 'in_app': {'sum': 5998, 'count': 13340, 'pct': 45.0}, 'online_review': {'sum': 3135, 'count': 9602, 'pct': 32.6}, 'staff_shift_note': {'sum': 0, 'count': 8347, 'pct': 0.0}}
- overall missing: 27.7%
- store_ids not in master: 0
## Locality naming potential

- blank-store records containing some locality-like token (loose upper bound): 212460 of 10999
- CAVEAT: this counter is broken as written (it sums matches across 60 store
  patterns and uses the first token of each locality, e.g. "Nagar", "Road",
  "Sector", which match everywhere). Treat the number as meaningless; the real
  locality-resolution rate will be measured properly in the store-resolver
  phase using full locality phrases and full store names.
## Labelled sample composition

- labelled rows: 3000; joined rows found in stream: 3000
- issue types present: 33 of 33
- severity counts: {'low': 1696, 'medium': 743, 'high': 520, 'critical': 41}
- actionable counts: {'1': 1776, '0': 1224}
- labelled rows per week: {Period('2026-03-30/2026-04-05', 'W-SUN'): 209, Period('2026-04-06/2026-04-12', 'W-SUN'): 209, Period('2026-04-13/2026-04-19', 'W-SUN'): 224, Period('2026-04-20/2026-04-26', 'W-SUN'): 235, Period('2026-04-27/2026-05-03', 'W-SUN'): 218, Period('2026-05-04/2026-05-10', 'W-SUN'): 219, Period('2026-05-11/2026-05-17', 'W-SUN'): 211, Period('2026-05-18/2026-05-24', 'W-SUN'): 237, Period('2026-05-25/2026-05-31', 'W-SUN'): 281, Period('2026-06-01/2026-06-07', 'W-SUN'): 223, Period('2026-06-08/2026-06-14', 'W-SUN'): 259, Period('2026-06-15/2026-06-21', 'W-SUN'): 227, Period('2026-06-22/2026-06-28', 'W-SUN'): 248}
- per-type label counts (top/bottom):
  - NI02: 214
  - NI01: 211
  - IT23: 167
  - IT14: 137
  - IT24: 127
  - IT01: 121
  - IT15: 117
  - IT20: 111
  - IT05: 59
  - IT12: 57
  - IT08: 52
  - IT17: 50
  - IT09: 46
  - IT18: 45
  - IT10: 45
  - IT04: 37
## Actionable/severity by category (train)

- IT01: n=121, actionable=0.58, severity={'low': 90, 'medium': 22, 'high': 9}
- IT02: n=68, actionable=0.90, severity={'low': 42, 'medium': 22, 'high': 4}
- IT03: n=106, actionable=0.61, severity={'low': 68, 'medium': 29, 'high': 9}
- IT04: n=37, actionable=0.76, severity={'high': 33, 'critical': 4}
- IT05: n=59, actionable=0.98, severity={'medium': 34, 'low': 16, 'high': 9}
- IT06: n=59, actionable=0.90, severity={'high': 53, 'critical': 6}
- IT07: n=69, actionable=0.71, severity={'low': 45, 'medium': 16, 'high': 8}
- IT08: n=52, actionable=0.85, severity={'high': 50, 'critical': 2}
- IT09: n=46, actionable=0.83, severity={'low': 21, 'medium': 17, 'high': 8}
- IT10: n=45, actionable=0.82, severity={'high': 38, 'critical': 7}
- IT11: n=95, actionable=0.78, severity={'low': 62, 'medium': 23, 'high': 10}
- IT12: n=57, actionable=0.65, severity={'low': 35, 'medium': 16, 'high': 6}
- IT13: n=59, actionable=0.68, severity={'low': 36, 'medium': 14, 'high': 9}
- IT14: n=137, actionable=0.66, severity={'low': 94, 'medium': 29, 'high': 14}
- IT15: n=117, actionable=0.69, severity={'low': 71, 'medium': 33, 'high': 13}
- IT16: n=75, actionable=0.73, severity={'high': 66, 'critical': 9}
- IT17: n=50, actionable=0.76, severity={'high': 46, 'critical': 4}
- IT18: n=45, actionable=0.73, severity={'high': 36, 'critical': 9}
- IT19: n=89, actionable=0.61, severity={'low': 60, 'medium': 21, 'high': 8}
- IT20: n=111, actionable=0.59, severity={'low': 78, 'medium': 25, 'high': 8}
- IT21: n=64, actionable=0.59, severity={'low': 45, 'medium': 10, 'high': 9}
- IT22: n=74, actionable=0.64, severity={'low': 52, 'medium': 18, 'high': 4}
- IT23: n=167, actionable=0.72, severity={'medium': 129, 'low': 28, 'high': 10}
- IT24: n=127, actionable=0.68, severity={'low': 94, 'medium': 25, 'high': 8}
- IT25: n=86, actionable=0.70, severity={'low': 57, 'medium': 20, 'high': 9}
- IT26: n=107, actionable=0.78, severity={'low': 79, 'medium': 20, 'high': 8}
- IT27: n=105, actionable=0.67, severity={'medium': 90, 'high': 15}
- IT28: n=106, actionable=0.77, severity={'medium': 89, 'low': 9, 'high': 8}
- IT29: n=87, actionable=0.69, severity={'low': 64, 'medium': 19, 'high': 4}
- IT30: n=83, actionable=0.69, severity={'low': 53, 'medium': 22, 'high': 8}
- NI01: n=211, actionable=0.00, severity={'low': 211}
- NI02: n=214, actionable=0.00, severity={'low': 214}
- NI03: n=72, actionable=0.00, severity={'low': 72}
## Duplicate texts

- duplicated text rows: 1912; unique duplicated texts: 647
- labelled duplicated texts with conflicting issue types: 0
## Text shape by channel

- call_centre_ticket: mean len 348, p5 199, p95 445
- in_app: mean len 67, p5 27, p95 129
- online_review: mean len 144, p5 41, p95 274
- staff_shift_note: mean len 65, p5 35, p95 97
## Stores and volume

- per-format feedback volume (mean/median): {'Saffron Express': {'mean': 154.0, 'median': 153.0}, 'Saffron Hyper': {'mean': 1114.0, 'median': 1157.0}, 'Saffron Market': {'mean': 388.0, 'median': 384.0}}
- footfall range: 2900..62500
## Worked incident (public)

- [{'incident_id': 'EX-1', 'store_ids': 'ST-D69EG', 'store_first_week_starts': '2026-04-27', 'issue_type_id': 'IT17', 'onset_week_start': '2026-04-27', 'naive_detect_week_start': '2026-05-18', 'last_week_start': '2026-06-08'}]
- records at that store after 2026-04-01: 438
## Taxonomy examples column

- types with examples text: 33 of 33