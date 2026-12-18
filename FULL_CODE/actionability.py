"""RT-05 actionability rules.

Actionability requires all of:
1. a real issue category (IT01-IT30),
2. a specific operational problem,
3. routeability to a known store or a store-free issue category,
4. agreement from the text classifier/model where supplied.
"""

import re

ROUTE_FREE_TYPES = {f"IT{i}" for i in range(23, 30)}

GENERIC_RANT_CUES = (
    "worst store ever",
    "very bad store",
    "bad experience",
    "poor service",
    "terrible store",
    "not happy",
    "hate this",
)

SPECIFIC_DETAIL_CUES = (
    "at ", " in ", "from ", "since ", "yesterday", "today", "tomorrow",
    "morning", "afternoon", "evening", "night", "week", "last ",
    "counter", "cashier", "billing", "aisle", "shelf", "freezer",
    "chiller", "fridge", "order", "delivery", "refund", "payment",
    "app", "website", "parking", "washroom", "rotten", "expired",
    "broken", "leaking", "missing", "wrong", "damaged",
)

GENERIC_SHORT_TEXTS = {
    "bad", "bad service", "bad store", "poor", "poor service",
    "terrible", "terrible service", "worst", "worst store",
    "refund problem", "delivery problem", "payment problem",
    "app problem", "order problem",
}

_WORD_RE = re.compile(r"[^a-z0-9\s]")


def normalise_actionability_text(text: str) -> str:
    norm = (text or "").lower()
    norm = _WORD_RE.sub(" ", norm)
    return re.sub(r"\s+", " ", norm).strip()


def is_real_issue(issue_type_id: str) -> bool:
    """Return true only for an operational issue category."""
    return bool(issue_type_id) and issue_type_id.startswith("IT")


def is_specific_feedback(text: str) -> bool:
    """Reject generic rants and require concrete text detail."""
    norm = normalise_actionability_text(text)
    if not norm or norm in GENERIC_SHORT_TEXTS:
        return False
    if any(cue in f" {norm} " for cue in GENERIC_RANT_CUES):
        return False

    has_detail_cue = (
        any(cue in f" {norm} " for cue in SPECIFIC_DETAIL_CUES)
        or any(char.isdigit() for char in norm)
    )
    return len(norm) >= 12 and has_detail_cue


def is_routeable(issue_type_id: str, known_store: bool) -> bool:
    """Require a known store except for route-free IT23-IT29 categories."""
    return bool(known_store) or issue_type_id in ROUTE_FREE_TYPES


def classify_actionable(issue_type_id: str, text: str, known_store: bool,
                        model_probability: float = 1.0) -> dict:
    """Evaluate every official actionability condition independently."""
    real_issue = is_real_issue(issue_type_id)
    specific = is_specific_feedback(text)
    routeable = is_routeable(issue_type_id, known_store)
    model_agrees = model_probability >= 0.5
    return {
        "real_issue": real_issue,
        "specific": specific,
        "routeable": routeable,
        "model_agrees": model_agrees,
        "actionable": int(real_issue and specific and routeable and model_agrees),
    }
