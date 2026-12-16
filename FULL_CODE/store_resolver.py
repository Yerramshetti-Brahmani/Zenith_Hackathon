"""Phase 2: resolve the store a feedback record is about.

For records with a missing `store_id`, try to recover the store from the text:
1. full store name ("saffron hyper kothrud"),
2. format word + locality ("express kothrud"),
3. locality alone ("kothrud"), only when exactly one store has that locality.

Everything is case-insensitive and reads only pack files, so the module is safe
to reuse inside the causal detector.

CLI usage:
    python FULL_CODE/store_resolver.py --feedback data/feedback.csv \
        --stores data/store_master.csv
prints resolution statistics.
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

import pandas as pd

FORMATS = ("Saffron Hyper", "Saffron Market", "Saffron Express")
FORMAT_WORDS = ("hyper", "market", "express")
_NAME_RE = re.compile(r"^Saffron\s+(?:Hyper|Market|Express)\s+")


def locality_of(store_name: str) -> str:
    """'Saffron Market Kothrud' -> 'Kothrud' (taxonomy's locality rule)."""
    return _NAME_RE.sub("", store_name).strip()


def build_store_tables(stores: pd.DataFrame) -> dict:
    """Precompute lookup tables used by the resolver."""
    loc = stores.store_name.map(locality_of)
    by_loc: dict[str, list[str]] = {}
    for sid, l in zip(stores.store_id, loc):
        by_loc.setdefault(l.lower(), []).append(sid)
    full_names = {r.store_name.lower(): r.store_id for r in stores.itertuples()}
    # (format word, locality) -> store id, for localities shared by formats
    format_loc = {}
    for r, l in zip(stores.itertuples(), loc):
        fmt = r.store_name.split()[1].lower()  # 'hyper' | 'market' | 'express'
        format_loc[(fmt, l.lower())] = r.store_id
    return {
        "ids": set(stores.store_id),
        "by_loc": by_loc,
        "full_names": full_names,
        "format_loc": format_loc,
        "meta": stores.set_index("store_id"),
    }


def resolve_store_ids(fb: pd.DataFrame, tables: dict) -> pd.DataFrame:
    """Return fb with store_id_eff / store_region / store_format / resolution."""
    out = fb.copy()
    low = out.text.str.lower()
    eff, how = [], []
    name_tab = tables["full_names"]
    loc_tab = tables["by_loc"]
    fmt_tab = tables["format_loc"]
    for sid, txt in zip(out.store_id, low):
        if sid:
            eff.append(sid)
            how.append("given")
            continue
        store = ""
        tag = "unresolved"
        for name, s in name_tab.items():
            if name in txt:
                store, tag = s, "full_name"
                break
        if not store:
            for word in FORMAT_WORDS:
                i = txt.find(word)
                if i >= 0:
                    rest = txt[i + len(word):].lstrip(" ,:-")
                    for l, sids in loc_tab.items():
                        if rest.startswith(l) or (l and f" {l}" in rest[: len(l) + 2]):
                            if (word, l) in fmt_tab:
                                store, tag = fmt_tab[(word, l)], "format_hint"
                                break
                    if store:
                        break
        if not store:
            # locality alone, only when unambiguous
            hits = {s for l, sids in loc_tab.items() if l and l in txt for s in sids}
            if len(hits) == 1:
                store = next(iter(hits))
                tag = "locality_unique"
            elif len(hits) > 1:
                tag = "ambiguous_locality"
        eff.append(store)
        how.append(tag)
    out["store_id_eff"] = eff
    out["store_resolution"] = how
    meta = tables["meta"]
    out["store_region"] = out.store_id_eff.map(meta.region)
    out["store_format"] = out.store_id_eff.map(meta.format)
    return out


def resolution_stats(resolved: pd.DataFrame) -> pd.DataFrame:
    blank = resolved[resolved.store_id == ""]
    return (
        blank.groupby(["channel", "store_resolution"]).size()
        .rename("n").reset_index()
        .pivot(index="channel", columns="store_resolution", values="n")
        .fillna(0).astype(int)
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--feedback", required=True)
    ap.add_argument("--stores", required=True)
    a = ap.parse_args()
    fb = pd.read_csv(a.feedback, dtype=str, keep_default_na=False)
    stores = pd.read_csv(a.stores, dtype=str, keep_default_na=False)
    tables = build_store_tables(stores)
    dup_loc = {l: s for l, s in tables["by_loc"].items() if len(s) > 1}
    print("localities shared by >1 store:", len(dup_loc), list(dup_loc)[:5])
    res = resolve_store_ids(fb, tables)
    blank = res[res.store_id == ""]
    print("blank-store rows:", len(blank))
    print(resolution_stats(res).to_string())
    got = blank[blank.store_id_eff != ""]
    print(f"resolved {len(got)}/{len(blank)} = {len(got)/max(len(blank),1)*100:.1f}% of blank-store rows")
    print("overall known-store coverage:",
          f"{(res.store_id_eff != '').mean()*100:.1f}% of {len(res)}")


if __name__ == "__main__":
    main()
