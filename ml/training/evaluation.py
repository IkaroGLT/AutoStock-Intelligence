"""Avaliação temporal com origens móveis (rolling origin).

Para cada origem ``t`` (último dia conhecido), o forecaster recebe apenas dados
até ``t`` e prevê ``t+1..t+h``. As origens avançam de ``h`` em ``h`` dias dentro do
período avaliado, então as janelas não se sobrepõem e nenhum dado futuro é visto.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ml.config import HORIZON_DAYS, MIN_CONTEXT
from ml.training.metrics import bias, mae, wape


def rolling_origins(after, until, horizon: int = HORIZON_DAYS) -> list:
    after, until = pd.Timestamp(after), pd.Timestamp(until)
    origins, o = [], after
    step = pd.Timedelta(days=horizon)
    while o + step <= until:
        origins.append(o)
        o = o + step
    return origins


def evaluate_forecaster(forecaster, daily: pd.DataFrame, after, until, horizon: int = HORIZON_DAYS) -> dict:
    """Avalia um forecaster em janelas de ``horizon`` dias no intervalo (after, until]."""
    wide = daily.pivot(index="data", columns="sku", values="quantidade").sort_index()
    day = pd.Timedelta(days=1)
    actual, predicted, tot_a, tot_p = [], [], [], []
    n_windows = 0
    skus_used = set()
    for origin in rolling_origins(after, until, horizon):
        histories, futures = {}, {}
        for sku in wide.columns:
            past = wide[sku].loc[:origin].dropna()
            if len(past) < MIN_CONTEXT:
                continue
            fut = wide[sku].loc[origin + day: origin + horizon * day]
            if len(fut) != horizon or fut.isna().any():
                continue
            histories[sku] = past.to_numpy(dtype=float)
            futures[sku] = fut.to_numpy(dtype=float)
        if not histories:
            continue
        preds = forecaster(histories, origin + day, horizon)
        n_windows += 1
        for sku in histories:
            p = np.clip(np.asarray(preds[sku], dtype=float), 0.0, None)
            actual.extend(futures[sku])
            predicted.extend(p)
            tot_a.append(futures[sku].sum())
            tot_p.append(p.sum())
            skus_used.add(sku)
    return {
        "mae": _r(mae(actual, predicted)),
        "wape": _r(wape(actual, predicted)),
        "vies": _r(bias(actual, predicted)),
        "wape_total_horizonte": _r(wape(tot_a, tot_p)),
        "n_previsoes": int(len(actual)),
        "n_janelas": int(n_windows),
        "n_skus": int(len(skus_used)),
    }


def _r(x: float):
    return None if x is None or not np.isfinite(x) else round(float(x), 4)
