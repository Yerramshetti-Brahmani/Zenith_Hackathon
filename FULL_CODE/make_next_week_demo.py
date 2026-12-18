"""Create data_demo/: a copy of the pack plus one synthetic next week.

Purpose: demonstrate the prototype end to end on a fresh week without ever
touching the real data/ or submission/ files. The demo week contains routine
multilingual feedback across all regions and channels, praise and spam, plus a
planted refrigeration incident (IT10) ramping at one mid-size store so the
emerging detector has something real to catch.

    .venv\\Scripts\\python.exe FULL_CODE\\make_next_week_demo.py
"""
from __future__ import annotations

import random
import shutil
import string
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data"
DST = ROOT / "data_demo"
rng = random.Random(20260928)

ROUTINE = [
    ("online_review", "IT01", "Billing counter pe sirf 2 lanes khali the, queue 20 minute."),
    ("online_review", "IT14", "Basics like atta and dal out of stock since Friday. Not okay."),
    ("online_review", "IT15", "Sabzi section mein tomatoes soft aur stale the, disappointed."),
    ("online_review", "IT06", "Dairy aisle ke paas foul smell thi, please clean properly."),
    ("online_review", "IT12", "Carry bag ke liye alag charge liya without telling, feels wrong."),
    ("in_app", "IT23", "My delivery slot was 7-9pm, arrived 10:40pm. Second time this month."),
    ("in_app", "IT27", "UPI payment deducted but order failed, refund not credited yet."),
    ("in_app", "IT26", "App crashes on the offers page every time after latest update."),
    ("in_app", "IT28", "Return requested 6 days ago, refund status still shows processing."),
    ("in_app", "NI01", "Loved the fresh bakery section today, staff very polite. Thank you!"),
    ("staff_shift_note", "IT02", "Saturday rush pe floor pe sirf 3 log the, queue manage nahi hua."),
    ("staff_shift_note", "IT11", "Section 4 ki lights flicker kar rahi hain, AMC engineer inform kiya."),
    ("staff_shift_note", "IT14", "Milk indent kam pad gaya, 9am tak OOS, higher indent mangwaya."),
    ("staff_shift_note", "IT16", "FEFO check: 2 curd packs near expiry, pulled from shelf."),
    ("staff_shift_note", "NI02", "SM asked to confirm weekend roster by Thursday, routine note."),
    ("call_centre_ticket", "IT24", "Agent: namaste, Saffron care, kaise madad karun? Customer: order mein rice aur oil missing tha, refund chahiye."),
    ("call_centre_ticket", "IT19", "Agent: boliye? Customer: shelf par Rs 89 tag tha, bill mein Rs 112 laga. Kaise?"),
    ("call_centre_ticket", "IT30", "Agent: haan ji? Customer: weighing par extra charge ho gaya, double scan hua bill mein."),
    ("call_centre_ticket", "NI03", "Agent: ... Customer: [inaudible] offer coupon offer offer WIN BIG click here now."),
    ("call_centre_ticket", "IT22", "Agent: kya madad? Customer: gluten-free atta stock kab aayega, har week poochna padta hai."),
    ("online_review", "IT13", "Parking enter karne ka rasta blocked tha, 15 minute waste hue."),
    ("online_review", "IT07", "Aisles messy aur trolleys har jagah, store upkeep poor this week."),
    ("in_app", "IT29", "Loyalty points redeem nahi ho rahe, coupon code invalid dikhata hai."),
    ("in_app", "IT25", "Delivery box crushed tha, oil bottle leak ho gayi, replacement needed."),
    ("staff_shift_note", "IT03", "Customer complaint: billing staff ne barcode scan karne mein help nahi ki."),
    ("call_centre_ticket", "IT20", "Agent: haan? Customer: Diwali offer bill par apply nahi hua, full price kata."),
    ("online_review", "IT18", "Packet par ingredient list galat printed hai, allergen info missing, serious issue."),
    ("online_review", "IT21", "Saffron Select biscuits stale taste, private label quality down."),
]
INCIDENT = [
    ("staff_shift_note", "frzr unit 3 temperature rising overnight, thaw risk, vendor ticket raised urgently"),
    ("online_review", "Frozen section ice cream completely melted, freezer seems broken since morning"),
    ("call_centre_ticket", "Agent: Saffron care, boliye. Customer: kal se frozen paneer kharab ho raha hai, freezer garam hai, replacement chahiye."),
    ("in_app", "Freezer aisle products soft and sweating, please check cold chain immediately"),
    ("staff_shift_note", "frzr repair pending, stock shifted to chiller 2, spoilage risk high, escalation needed"),
]


def rid() -> str:
    return "FB-" + "".join(rng.choices(string.ascii_uppercase + string.digits, k=8))


def stamp(base: datetime) -> str:
    return (base + timedelta(minutes=rng.randrange(0, 7 * 24 * 60))
            - timedelta(days=7 - rng.random())).strftime("%Y-%m-%dT%H:%M:%S")


def main() -> None:
    if DST.exists():
        shutil.rmtree(DST)
    shutil.copytree(SRC, DST)
    fb = pd.read_csv(DST / "feedback.csv", dtype=str, keep_default_na=False)
    cal = pd.read_csv(DST / "week_calendar.csv", dtype=str, keep_default_na=False)
    stores = pd.read_csv(DST / "store_master.csv", dtype=str, keep_default_na=False)
    last_end = pd.to_datetime(cal.week_end).max()
    wk_start = last_end + pd.Timedelta(days=1)
    wk_end = wk_start + pd.Timedelta(days=6)
    new_index = str(int(cal.week_index.astype(int).max()) + 1)
    cal.loc[len(cal)] = [new_index, wk_start.strftime("%Y-%m-%d"),
                         wk_end.strftime("%Y-%m-%d"), "test"]
    cal.to_csv(DST / "week_calendar.csv", index=False)

    rows = []
    regions = stores.region.unique().tolist()
    for region in regions:
        reg_stores = stores[stores.region == region]
        for _ in range(110):
            ch, itype, text = ROUTINE[rng.randrange(len(ROUTINE))]
            store = reg_stores.iloc[rng.randrange(len(reg_stores))]
            known = ch == "staff_shift_note" or rng.random() < 0.6
            rating = ""
            if ch in ("online_review", "in_app"):
                rating = "1" if not itype.startswith("NI") else (
                    "5" if itype == "NI01" else str(rng.choice([2, 3, 4])))
            rows.append({
                "feedback_id": rid(), "channel": ch,
                "created_at": stamp(wk_start),
                "store_id": store.store_id if known else "",
                "rating": rating,
                "text": (text if known else
                         f"{store.store_name} store. {text}" if rng.random() < 0.35
                         else text),
            })
    inc_store = stores[stores.format == "Saffron Market"].iloc[0]
    locality = inc_store.store_name.split()[-1]
    for ch, text in INCIDENT:
        known = ch == "staff_shift_note"
        rating = "" if ch not in ("online_review", "in_app") else "1"
        rows.append({"feedback_id": rid(), "channel": ch,
                     "created_at": stamp(wk_start),
                     "store_id": inc_store.store_id if known else "",
                     "rating": rating,
                     "text": text if known else f"{locality} branch. {text}"})
    fb_new = pd.concat([fb, pd.DataFrame(rows)], ignore_index=True)
    fb_new.to_csv(DST / "feedback.csv", index=False)
    print("demo week:", wk_start.date(), "to", wk_end.date(),
          "| added rows:", len(rows), "| incident store:",
          inc_store.store_id, inc_store.store_name, "| total rows:", len(fb_new))


if __name__ == "__main__":
    main()
