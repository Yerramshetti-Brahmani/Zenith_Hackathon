"""Store-exposure helpers for fair issue-volume comparisons.

The preferred denominator is average weekly footfall. When it is missing or
non-positive, square footage is used as an explicit fallback. Rows with neither
valid denominator are not normalised and retain an explicit ``None`` exposure.
"""

from __future__ import annotations

from typing import Iterable

import pandas as pd

DEFAULT_EXPOSURE = 10_000.0


def positive_metadata(value: object) -> float | None:
    if value is None:
        return None
    try:
        number = float(str(value).strip())
    except (TypeError, ValueError):
        return None
    if number != number or number <= 0:
        return None
    return number


def add_store_exposure(stores: pd.DataFrame) -> pd.DataFrame:
    out = stores.copy()
    footfall = out["avg_weekly_footfall"].map(positive_metadata) if "avg_weekly_footfall" in out else pd.Series([None] * len(out), index=out.index)
    square_feet = out["size_sqft"].map(positive_metadata) if "size_sqft" in out else pd.Series([None] * len(out), index=out.index)
    out["store_exposure"] = footfall.where(footfall.notna(), square_feet)
    out["exposure_basis"] = [
        "footfall" if footfall_value is not None
        else "square_feet" if square_feet_value is not None
        else "unavailable"
        for footfall_value, square_feet_value in zip(footfall, square_feet)
    ]
    return out


def store_exposure_map(stores: pd.DataFrame) -> dict[str, float | None]:
    enriched = add_store_exposure(stores)
    if "store_id" not in enriched:
        return {}
    return {
        str(store_id): positive_metadata(exposure)
        for store_id, exposure in zip(
            enriched["store_id"], enriched["store_exposure"]
        )
    }


def normalise_count(count: float, exposure: float | None,
                    scale: float = DEFAULT_EXPOSURE) -> float | None:
    exposure_value = positive_metadata(exposure)
    if exposure_value is None:
        return None
    try:
        count_value = float(count)
    except (TypeError, ValueError):
        return None
    if count_value < 0:
        return None
    return count_value * scale / exposure_value


def normalised_issue_counts(counts: Iterable[tuple[str, float]],
                            stores: pd.DataFrame) -> dict[str, float | None]:
    exposures = store_exposure_map(stores)
    return {
        store_id: normalise_count(count, exposures.get(store_id))
        for store_id, count in counts
    }


def normalised_baseline(current_count: float, prior_average: float,
                        exposure: float | None) -> tuple[float, float]:
    """Return (normalised_current, normalised_baseline).

    With no reliable exposure, both values are raw counts so existing
    detections remain available, but the caller must treat this as a fallback.
    """
    current = normalise_count(current_count, exposure)
    baseline = normalise_count(prior_average, exposure)
    if current is None or baseline is None:
        return float(current_count), float(prior_average)
    return current, baseline


def regional_normalised_volume(report: pd.DataFrame, stores: pd.DataFrame,
                               *, issue_type_column: str = "issue_type_id",
                               store_column: str = "store_id_eff",
                               count_column: str = "n") -> pd.DataFrame:
    """Aggregate issue counts after dividing by reliable regional exposure.

    Missing and invalid store metadata is omitted from the denominator. If no
    store with valid exposure is represented, ``normalised_volume`` is None;
    callers must not silently interpret that as zero.
    """
    if report.empty:
        return report.assign(normalised_volume=pd.Series(dtype="float64"))

    exposures = add_store_exposure(stores).set_index("store_id")
    out = report.merge(
        exposures[["store_exposure"]],
        left_on=store_column,
        right_index=True,
        how="left",
    )
    out["normalised_volume"] = out.apply(
        lambda row: normalise_count(
            row[count_column],
            row["store_exposure"],
        ),
        axis=1,
    )
    return out
