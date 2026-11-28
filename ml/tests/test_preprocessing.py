import unittest

import numpy as np
import pandas as pd

from ml.preprocessing.cleaning import clean_sales, parse_dates
from ml.preprocessing.features import (
    FEATURE_COLUMNS,
    aggregate_daily,
    build_training_frame,
    feature_matrix,
    validate_continuity,
)
from ml.preprocessing.split import split_frame, temporal_split
from ml.preprocessing.synthetic import generate_raw_movements
from ml.training.metrics import bias, mae, wape


class CleaningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw, cls.truth = generate_raw_movements(n_skus=5, n_days=200, seed=7, return_truth=True)
        cls.sales, cls.report = clean_sales(cls.raw)

    def test_balance_of_rows_is_consistent(self):
        self.assertTrue(self.report["balanco_ok"])
        self.assertGreater(self.report["duplicadas_removidas"], 0)
        self.assertGreater(self.report["canceladas_removidas"], 0)
        self.assertGreater(self.report["nao_venda_total"], 0)

    def test_cleaning_recovers_true_demand_exactly(self):
        daily = aggregate_daily(self.sales, end_date=self.truth["data"].max())
        merged = daily.merge(self.truth, on=["sku", "data"], suffixes=("_limpo", "_real"))
        self.assertGreater(len(merged), 500)
        self.assertTrue(np.allclose(merged["quantidade_limpo"], merged["quantidade_real"]))

    def test_only_positive_quantities_valid_skus_and_dates(self):
        self.assertTrue((self.sales["quantidade"] > 0).all())
        self.assertTrue((self.sales["sku"] != "").all())
        self.assertFalse(self.sales["data"].isna().any())

    def test_stock_movements_are_not_demand(self):
        raw = pd.DataFrame({
            "movimentacao_id": ["1", "2", "3", "4"],
            "sku": ["A", "A", "A", "A"],
            "tipo": ["entrada", "AJUSTE", "perda", "venda"],
            "quantidade": [100, 5, 3, 2],
            "data": ["2026-01-01"] * 4,
        })
        sales, rep = clean_sales(raw)
        self.assertEqual(len(sales), 1)
        self.assertEqual(float(sales["quantidade"].iloc[0]), 2.0)
        self.assertEqual(rep["nao_venda_por_tipo"], {"ENTRADA": 1, "AJUSTE": 1, "PERDA": 1})

    def test_duplicates_by_id_and_without_id(self):
        raw = pd.DataFrame({
            "movimentacao_id": ["1", "1", None, None],
            "sku": ["A", "A", "A", "A"], "tipo": ["VENDA"] * 4,
            "quantidade": [2, 2, 3, 3], "data": ["2026-01-01"] * 4,
        })
        sales, rep = clean_sales(raw)
        self.assertEqual(rep["duplicadas_removidas"], 2)
        self.assertEqual(len(sales), 2)

    def test_missing_required_columns_raises(self):
        with self.assertRaises(ValueError):
            clean_sales(pd.DataFrame({"sku": ["A"]}))

    def test_parse_dates_formats(self):
        s = pd.Series(["2026-03-05", "05/03/2026", "2026-03-05 10:30:00", "31/02/2026", "xx", None])
        out = parse_dates(s)
        self.assertEqual(out.iloc[0], pd.Timestamp("2026-03-05"))
        self.assertEqual(out.iloc[1], pd.Timestamp("2026-03-05"))
        self.assertEqual(out.iloc[2], pd.Timestamp("2026-03-05"))
        self.assertTrue(out.iloc[3:].isna().all())

    def test_all_invalid_gives_empty_result_without_error(self):
        raw = pd.DataFrame({"sku": ["A"], "tipo": ["VENDA"], "quantidade": [-1], "data": ["2026-01-01"]})
        sales, rep = clean_sales(raw)
        self.assertTrue(sales.empty)
        self.assertEqual(rep["quantidade_invalida_removidas"], 1)


class FeatureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = generate_raw_movements(n_skus=4, n_days=150, seed=3)
        sales, _ = clean_sales(raw)
        cls.daily = aggregate_daily(sales)

    def test_daily_series_is_continuous_and_zero_filled(self):
        validate_continuity(self.daily)
        self.assertTrue((self.daily["quantidade"] >= 0).all())
        self.assertTrue((self.daily["quantidade"] == 0).any())

    def test_discontinuous_series_is_rejected(self):
        broken = self.daily.drop(self.daily.index[10])
        with self.assertRaises(ValueError):
            validate_continuity(broken)

    def test_training_frame_has_no_nan_and_expected_columns(self):
        frame = build_training_frame(self.daily)
        self.assertFalse(frame[list(FEATURE_COLUMNS)].isna().any().any())
        self.assertEqual(list(frame.columns[:3]), ["sku", "data", "y"])
        self.assertGreater(len(frame), 100)

    def test_vectorized_features_equal_row_by_row_features(self):
        frame = build_training_frame(self.daily)
        wide = self.daily.pivot(index="data", columns="sku", values="quantidade").sort_index()
        for _, row in frame.sample(n=100, random_state=1).iterrows():
            past = wide[row["sku"]].loc[: row["data"] - pd.Timedelta(days=1)].dropna().to_numpy(float)
            expected = feature_matrix([past], row["data"])[0]
            self.assertTrue(np.allclose(expected, row[list(FEATURE_COLUMNS)].to_numpy(float)))

    def test_features_do_not_use_the_future(self):
        frame = build_training_frame(self.daily)
        cutoff = frame["data"].sort_values().iloc[len(frame) // 2]
        altered = self.daily.copy()
        altered.loc[altered["data"] >= cutoff, "quantidade"] += 1000.0
        frame2 = build_training_frame(altered)
        a = frame[frame["data"] == cutoff].sort_values("sku")[list(FEATURE_COLUMNS)].to_numpy()
        b = frame2[frame2["data"] == cutoff].sort_values("sku")[list(FEATURE_COLUMNS)].to_numpy()
        self.assertTrue(np.allclose(a, b))  # alvo de hoje não entra nos atributos de hoje

    def test_feature_matrix_requires_enough_history(self):
        with self.assertRaises(ValueError):
            feature_matrix([np.ones(5)], "2026-01-01")


class SplitTests(unittest.TestCase):
    def setUp(self):
        raw = generate_raw_movements(n_skus=3, n_days=300, seed=5)
        sales, _ = clean_sales(raw)
        self.daily = aggregate_daily(sales)

    def test_chronological_non_overlapping_split(self):
        split = temporal_split(self.daily)
        frame = build_training_frame(self.daily)
        train, valid, test = split_frame(frame, split)
        self.assertLess(train["data"].max(), valid["data"].min())
        self.assertLess(valid["data"].max(), test["data"].min())
        self.assertEqual(len(train) + len(valid) + len(test), len(frame))
        self.assertLess(split.start, split.train_end)
        self.assertLess(split.train_end, split.valid_end)
        self.assertLess(split.valid_end, split.end)

    def test_too_little_history_raises(self):
        with self.assertRaises(ValueError):
            temporal_split(self.daily[self.daily["data"] < self.daily["data"].min() + pd.Timedelta(days=50)])

    def test_invalid_fractions_raise(self):
        with self.assertRaises(ValueError):
            temporal_split(self.daily, 0.9, 0.2)


class MetricTests(unittest.TestCase):
    def test_values(self):
        y, p = [10, 0, 10], [8, 1, 13]
        self.assertAlmostEqual(mae(y, p), 2.0)
        self.assertAlmostEqual(wape(y, p), 6 / 20)
        self.assertAlmostEqual(bias(y, p), (22 - 20) / 20)

    def test_zero_denominator_is_nan(self):
        self.assertTrue(np.isnan(wape([0, 0], [1, 1])))
        self.assertTrue(np.isnan(mae([], [])))


if __name__ == "__main__":
    unittest.main()
