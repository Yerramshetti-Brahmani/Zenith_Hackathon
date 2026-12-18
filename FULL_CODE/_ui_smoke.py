"""Headless smoke test: run every Saffron Pulse page through Streamlit's
AppTest so runtime errors surface locally, not on the cloud deployment."""
import sys
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
PAGES = ["Overview", "Store intelligence", "Emerging alerts",
         "Feedback explorer", "Action centre", "Regional reports",
         "Model trust centre"]

at = AppTest.from_file(str(ROOT / "FULL_CODE" / "app.py"), default_timeout=240)
at.run()
assert not at.exception, f"default page raised: {at.exception}"
nav = at.selectbox(key="Navigate" if "Navigate" in [s.key for s in at.selectbox]
                   else None)
for page in PAGES[1:]:
    # find the sidebar navigate selectbox by its label
    target = None
    for sb in at.selectbox:
        if "Navigate" in (sb.label or ""):
            target = sb
            break
    if target is None:
        raise SystemExit("navigate selectbox not found")
    target.set_value(page)
    at.run()
    assert not at.exception, f"{page} raised: {at.exception}"
    print("page OK:", page)
print("UI SMOKE PASSED")
