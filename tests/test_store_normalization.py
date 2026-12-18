import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "FULL_CODE"))

import store_normalization as sn


class StoreNormalizationTests(unittest.TestCase):
    def setUp(self):
        self.stores = pd.DataFrame([
            {"store_id": "LARGE", "avg_weekly_footfall": "10000",
             "size_sqft": "30000"},
            {"store_id": "SMALL", "avg_weekly_footfall": "2000",
             "size_sqft": "5000"},
            {"store_id": "SIZE_ONLY", "avg_weekly_footfall": "",
             "size_sqft": "8000"},
            {"store_id": "ZERO", "avg_weekly_footfall": "0",
             "size_sqft": "0"},
            {"store_id": "MISSING", "avg_weekly_footfall": "",
             "size_sqft": ""},
        ])

    def test_large_and_small_store_comparison_is_per_footfall(self):
        large = sn.normalise_count(10, sn.store_exposure_map(self.stores)["LARGE"])
        small = sn.normalise_count(4, sn.store_exposure_map(self.stores)["SMALL"])
        self.assertEqual(large, 10.0)
        self.assertEqual(small, 20.0)
        self.assertGreater(small, large)

    def test_different_footfall_levels_scale_separately(self):
        counts = sn.normalised_issue_counts(
            [("LARGE", 50), ("SMALL", 10)], self.stores
        )
        self.assertEqual(counts["LARGE"], 50.0)
        self.assertEqual(counts["SMALL"], 50.0)

    def test_missing_store_metadata_is_not_treated_as_zero(self):
        result = sn.normalise_count(5, sn.store_exposure_map(self.stores)["MISSING"])
        self.assertIsNone(result)
        self.assertEqual(
            sn.store_exposure_map(self.stores)["MISSING"],
            None,
        )

    def test_zero_and_invalid_metadata_are_unavailable(self):
        exposures = sn.store_exposure_map(self.stores)
        self.assertIsNone(exposures["ZERO"])
        for value in ("", "0", "-1", "bad", None):
            self.assertIsNone(sn.positive_metadata(value))

    def test_square_feet_is_only_a_fallback_for_missing_footfall(self):
        exposures = sn.store_exposure_map(self.stores)
        self.assertEqual(exposures["SIZE_ONLY"], 8000.0)

    def test_emerging_issue_is_visible_after_normalisation(self):
        large_current, large_baseline = sn.normalised_baseline(
            20, 5, sn.store_exposure_map(self.stores)["LARGE"]
        )
        small_current, small_baseline = sn.normalised_baseline(
            4, 1, sn.store_exposure_map(self.stores)["SMALL"]
        )
        self.assertGreater(large_current / large_baseline, 2.5)
        self.assertGreater(small_current / small_baseline, 2.5)

    def test_missing_metadata_keeps_raw_fallback_in_emerging_baseline(self):
        current, baseline = sn.normalised_baseline(
            6, 2, sn.store_exposure_map(self.stores)["MISSING"]
        )
        self.assertEqual((current, baseline), (6.0, 2.0))

    def test_regional_report_calculation(self):
        report = pd.DataFrame([
            {"region": "North", "issue_type_id": "IT10",
             "store_id_eff": "LARGE", "n": 10},
            {"region": "North", "issue_type_id": "IT10",
             "store_id_eff": "SMALL", "n": 4},
            {"region": "North", "issue_type_id": "IT10",
             "store_id_eff": "MISSING", "n": 5},
        ])
        result = sn.regional_normalised_volume(report, self.stores)
        large = result[result.store_id_eff == "LARGE"].normalised_volume.iloc[0]
        small = result[result.store_id_eff == "SMALL"].normalised_volume.iloc[0]
        missing = result[result.store_id_eff == "MISSING"].normalised_volume.iloc[0]
        self.assertEqual(large, 10.0)
        self.assertEqual(small, 20.0)
        self.assertTrue(pd.isna(missing))


if __name__ == "__main__":
    unittest.main()
