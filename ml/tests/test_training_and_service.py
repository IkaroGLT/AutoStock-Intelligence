import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from ml.config import MAX_HORIZON_DAYS, METADATA_FILE_NAME, MODEL_FILE_NAME
from ml.inference.forecasting import make_model_forecaster, recursive_forecast
from ml.inference.replenishment import avaliar_reposicao
from ml.inference.service import (
    ForecastService,
    InferenceFailedError,
    InsufficientHistoryError,
    InvalidHorizonError,
    ModelNotAvailableError,
)
from ml.preprocessing.build_dataset import build_daily_dataset
from ml.preprocessing.synthetic import generate_raw_movements
from ml.training.baseline import BASELINES
from ml.training.evaluation import evaluate_forecaster, rolling_origins
from ml.training.train import render_report, run_training, save_artifacts

TMP = None
DAILY = None
RESULT = None


def setUpModule():
    global TMP, DAILY, RESULT
    TMP = tempfile.TemporaryDirectory()
    raw = generate_raw_movements(n_skus=6, n_days=330, seed=11)
    DAILY, _ = build_daily_dataset(raw)
    RESULT = run_training(DAILY, fast=True)
    save_artifacts(RESULT, Path(TMP.name))


def tearDownModule():
    TMP.cleanup()


class ConstantModel:
    def __init__(self, value):
        self.value = value

    def predict(self, X):
        return np.full(len(X), self.value, dtype=float)


class BrokenModel:
    def predict(self, X):
        raise RuntimeError("falha simulada")


def history_of(sku="SKU-002"):
    return DAILY[DAILY["sku"] == sku].set_index("data")["quantidade"]


class BaselineAndEvaluationTests(unittest.TestCase):
    def test_baselines_shape_and_non_negative(self):
        hist = {"a": np.arange(40, dtype=float), "b": np.zeros(40)}
        for name, fn in BASELINES.items():
            out = fn(hist, pd.Timestamp("2026-01-01"), 7)
            for sku in hist:
                self.assertEqual(out[sku].shape, (7,), name)
                self.assertTrue((out[sku] >= 0).all(), name)

    def test_seasonal_naive_repeats_same_weekday(self):
        h = np.arange(1, 15, dtype=float)
        out = BASELINES["sazonal_ingenuo_7"]({"x": h}, pd.Timestamp("2026-01-01"), 7)["x"]
        self.assertTrue(np.array_equal(out, h[-7:]))

    def test_origins_do_not_overlap_and_stay_inside_period(self):
        origins = rolling_origins("2026-01-01", "2026-01-30", 7)
        self.assertEqual(len(origins), 4)
        self.assertEqual((origins[1] - origins[0]).days, 7)
        self.assertLessEqual(origins[-1] + pd.Timedelta(days=7), pd.Timestamp("2026-01-30"))

    def test_perfect_forecaster_has_zero_error(self):
        wide = DAILY.pivot(index="data", columns="sku", values="quantidade")

        def oracle(histories, first_date, horizon):
            return {s: wide[s].loc[first_date: first_date + pd.Timedelta(days=horizon - 1)].to_numpy() for s in histories}

        split = RESULT.metadata["divisao_temporal"]
        m = evaluate_forecaster(oracle, DAILY, split["valid_end"], split["end"])
        self.assertEqual(m["mae"], 0.0)
        self.assertEqual(m["wape"], 0.0)
        self.assertGreater(m["n_janelas"], 3)

    def test_forecaster_only_sees_past(self):
        seen = []

        def spy(histories, first_date, horizon):
            for h in histories.values():
                seen.append(len(h))
            return {s: np.zeros(horizon) for s in histories}

        split = RESULT.metadata["divisao_temporal"]
        evaluate_forecaster(spy, DAILY, split["train_end"], split["valid_end"])
        self.assertTrue(len(seen) > 0)
        max_possible = (pd.Timestamp(split["valid_end"]) - DAILY["data"].min()).days + 1
        self.assertLessEqual(max(seen), max_possible)


class TrainingTests(unittest.TestCase):
    def test_metadata_is_complete(self):
        md = RESULT.metadata
        for key in ("versao_modelo", "treinado_em", "algoritmo", "parametros", "semente", "atributos",
                    "divisao_temporal", "baselines", "candidatos_validacao", "modelo_final_teste",
                    "justificativa_selecao", "dados_sinteticos", "natureza_dados"):
            self.assertIn(key, md)
        self.assertTrue(md["dados_sinteticos"])
        self.assertEqual(set(md["candidatos_validacao"]), {"regressao_linear", "random_forest", "hist_gradient_boosting"})
        self.assertTrue(md["versao_modelo"].startswith("demand-v1-"))

    def test_leakage_checks_pass(self):
        self.assertTrue(RESULT.metadata["verificacoes_vazamento"]["todas_ok"])

    def test_split_dates_are_ordered(self):
        d = RESULT.metadata["divisao_temporal"]
        self.assertLess(d["start"], d["train_end"])
        self.assertLess(d["train_end"], d["valid_end"])
        self.assertLess(d["valid_end"], d["end"])

    def test_training_is_reproducible(self):
        again = run_training(DAILY, fast=True)
        self.assertEqual(again.metadata["versao_modelo"], RESULT.metadata["versao_modelo"])
        self.assertEqual(again.metadata["modelo_final_teste"], RESULT.metadata["modelo_final_teste"])
        self.assertEqual(again.metadata["algoritmo"], RESULT.metadata["algoritmo"])

    def test_artifacts_and_report(self):
        self.assertTrue((Path(TMP.name) / MODEL_FILE_NAME).exists())
        meta = json.loads((Path(TMP.name) / METADATA_FILE_NAME).read_text(encoding="utf-8"))
        self.assertEqual(meta["versao_modelo"], RESULT.metadata["versao_modelo"])
        report = render_report(RESULT.metadata)
        self.assertIn("sintéticos", report)
        self.assertIn("Limitações", report)

    def test_insufficient_data_for_training_raises(self):
        with self.assertRaises(ValueError):
            run_training(DAILY[DAILY["data"] < DAILY["data"].min() + pd.Timedelta(days=60)], fast=True)

    def test_recursive_forecast_never_negative_and_rejects_nan(self):
        h = {"x": np.ones(40)}
        out = recursive_forecast(ConstantModel(-5.0), h, "2026-01-01", 7)
        self.assertTrue((out["x"] == 0).all())
        with self.assertRaises(ValueError):
            recursive_forecast(ConstantModel(float("nan")), h, "2026-01-01", 7)
        with self.assertRaises(ValueError):
            recursive_forecast(ConstantModel(1.0), h, "2026-01-01", 0)

    def test_trained_model_runs_through_forecaster_adapter(self):
        fc = make_model_forecaster(RESULT.model)
        out = fc({"x": history_of().to_numpy()}, "2026-11-10", 7)
        self.assertEqual(out["x"].shape, (7,))


class ServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.service = ForecastService.load(Path(TMP.name))

    def test_prediction_format(self):
        r = self.service.predict("SKU-002", history_of(), 7, today=pd.Timestamp("2026-11-10").date())
        self.assertEqual(r["produto_id"], "SKU-002")
        self.assertEqual(r["horizonte_dias"], 7)
        self.assertEqual(len(r["previsoes"]), 7)
        last = history_of().index.max()
        self.assertEqual(r["previsoes"][0]["data"], (last + pd.Timedelta(days=1)).strftime("%Y-%m-%d"))
        self.assertEqual(r["previsoes"][-1]["data"], (last + pd.Timedelta(days=7)).strftime("%Y-%m-%d"))
        self.assertTrue(all(p["quantidade_estimada"] >= 0 for p in r["previsoes"]))
        self.assertAlmostEqual(r["total_estimado"], sum(p["quantidade_estimada"] for p in r["previsoes"]), places=1)
        self.assertEqual(r["versao_modelo"], RESULT.metadata["versao_modelo"])
        self.assertTrue(r["gerado_em"])
        self.assertTrue(r["dados_sinteticos"])
        self.assertTrue(any("sintéticos" in a for a in r["avisos"]))

    def test_requested_horizon_is_respected(self):
        for h in (1, 3, 14):
            self.assertEqual(len(self.service.predict("X", history_of(), h)["previsoes"]), h)

    def test_horizon_above_evaluated_gets_warning(self):
        r = self.service.predict("X", history_of(), 14)
        self.assertTrue(any("acima do avaliado" in a for a in r["avisos"]))

    def test_invalid_horizons(self):
        for bad in (0, -1, MAX_HORIZON_DAYS + 1, "7", 3.5, None, True):
            with self.assertRaises(InvalidHorizonError, msg=repr(bad)):
                self.service.predict("X", history_of(), bad)

    def test_insufficient_history(self):
        with self.assertRaises(InsufficientHistoryError) as ctx:
            self.service.predict("X", history_of().iloc[:10], 7)
        self.assertEqual(ctx.exception.codigo, "HISTORICO_INSUFICIENTE")
        self.assertEqual(ctx.exception.detalhes["dias_historico"], 10)

    def test_empty_history(self):
        with self.assertRaises(InsufficientHistoryError):
            self.service.predict("X", pd.Series([], dtype=float), 7)

    def test_history_with_too_few_sales_days(self):
        idx = pd.date_range("2026-01-01", periods=60, freq="D")
        s = pd.Series(0.0, index=idx)
        s.iloc[[3, 40]] = 5.0
        with self.assertRaises(InsufficientHistoryError):
            self.service.predict("X", s, 7)

    def test_history_with_gaps_is_filled_with_zero(self):
        s = history_of().iloc[-120:]
        gappy = s.drop(s.index[[10, 11, 12, 50]])
        r = self.service.predict("X", gappy, 7)
        self.assertEqual(len(r["previsoes"]), 7)

    def test_stale_history_warns(self):
        r = self.service.predict("X", history_of(), 7, today=pd.Timestamp("2027-06-01").date())
        self.assertTrue(any("desatualizado" in a for a in r["avisos"]))

    def test_inference_failure_is_wrapped(self):
        svc = ForecastService(BrokenModel(), {"atributos": [], "dados_sinteticos": False})
        with self.assertRaises(InferenceFailedError):
            svc.predict("X", history_of(), 7)

    def test_nan_output_is_wrapped(self):
        svc = ForecastService(ConstantModel(float("nan")), {})
        with self.assertRaises(InferenceFailedError):
            svc.predict("X", history_of(), 7)

    def test_negative_model_output_is_clipped_to_zero(self):
        svc = ForecastService(ConstantModel(-9.0), {})
        r = svc.predict("X", history_of(), 7)
        self.assertTrue(all(p["quantidade_estimada"] == 0 for p in r["previsoes"]))
        self.assertEqual(r["total_estimado"], 0.0)

    def test_does_not_mutate_input(self):
        h = history_of()
        before = h.copy()
        self.service.predict("X", h, 7)
        pd.testing.assert_series_equal(h, before)


class LoadingTests(unittest.TestCase):
    def test_missing_model_raises(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ModelNotAvailableError):
                ForecastService.load(Path(d))

    def test_corrupted_model_raises(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / MODEL_FILE_NAME).write_bytes(b"lixo")
            (Path(d) / METADATA_FILE_NAME).write_text("{}", encoding="utf-8")
            with self.assertRaises(ModelNotAvailableError):
                ForecastService.load(Path(d))

    def test_incompatible_features_raise(self):
        with tempfile.TemporaryDirectory() as d:
            save_artifacts(RESULT, Path(d))
            meta_path = Path(d) / METADATA_FILE_NAME
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            meta["atributos"] = ["outra_coisa"]
            meta_path.write_text(json.dumps(meta), encoding="utf-8")
            with self.assertRaises(ModelNotAvailableError):
                ForecastService.load(Path(d))

    def test_model_loads_and_predicts_same_after_reload(self):
        a = ForecastService.load(Path(TMP.name)).predict("X", history_of(), 7)
        b = ForecastService.load(Path(TMP.name)).predict("X", history_of(), 7)
        self.assertEqual(a["previsoes"], b["previsoes"])


class ReplenishmentTests(unittest.TestCase):
    def test_statuses(self):
        self.assertEqual(avaliar_reposicao(100, 20, 30, 7)["status"], "OK")
        r = avaliar_reposicao(40, 20, 30, 7)
        self.assertEqual(r["status"], "ATENCAO")
        self.assertEqual(r["quantidade_sugerida"], 10)
        r = avaliar_reposicao(10, 20, 30.5, 7)
        self.assertEqual(r["status"], "REPOR")
        self.assertEqual(r["quantidade_sugerida"], 41)  # ceil(20 - (10-30.5))

    def test_missing_data_and_limitations(self):
        self.assertEqual(avaliar_reposicao(None, 5, 10, 7)["status"], "INDISPONIVEL")
        r = avaliar_reposicao(50, None, 10, 7)
        self.assertEqual(r["status"], "OK")
        self.assertTrue(any("Estoque mínimo não cadastrado" in x for x in r["limitacoes"]))
        self.assertTrue(any("Prazo de reposição" in x for x in r["limitacoes"]))
        self.assertFalse(any("Prazo de reposição" in x for x in avaliar_reposicao(50, 5, 10, 7, 3)["limitacoes"]))

    def test_invalid_inputs(self):
        for args in [(-1, 5, 10, 7), (5, -1, 10, 7), (5, 5, -1, 7), (5, 5, 1, 0)]:
            with self.assertRaises(ValueError):
                avaliar_reposicao(*args)


if __name__ == "__main__":
    unittest.main()
