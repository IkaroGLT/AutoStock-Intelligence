"""Organização temporal e engenharia de atributos (AS-07, Módulos 3 e 4).

Frequência escolhida: DIÁRIA. O horizonte pedido é de 7 dias; com agregação
semanal haveria apenas uma observação por horizonte e perderíamos o padrão
de dia da semana, que é forte em varejo. Dias sem venda viram demanda 0.

Todos os atributos usam somente informação ANTERIOR ao dia previsto (lags e
médias móveis são calculados sobre valores deslocados), sem vazamento do futuro.
O mesmo cálculo existe em duas versões que precisam coincidir exatamente:
``build_training_frame`` (vetorizada, para treino) e ``feature_matrix``
(linha a linha, para inferência recursiva). Os testes garantem a igualdade.
"""
from __future__ import annotations

from typing import Sequence

import numpy as np
import pandas as pd

from ml.config import LAGS, MIN_CONTEXT, ROLL_WINDOWS

FEATURE_COLUMNS = (
    [f"lag_{k}" for k in LAGS]
    + [f"roll_mean_{w}" for w in ROLL_WINDOWS]
    + [f"dow_{i}" for i in range(7)]
    + ["month_sin", "month_cos", "dom"]
)


def aggregate_daily(sales: pd.DataFrame, end_date=None) -> pd.DataFrame:
    """Agrega vendas por SKU e dia, preenchendo dias sem venda com 0.

    Cada SKU começa no seu primeiro dia de venda e termina em ``end_date``
    (por padrão, a última data de venda de qualquer produto).
    """
    if sales.empty:
        return pd.DataFrame(columns=["sku", "data", "quantidade", "categoria"])
    end = pd.Timestamp(end_date) if end_date is not None else sales["data"].max()
    categories = (
        sales.dropna(subset=["categoria"]).groupby("sku")["categoria"].first().to_dict()
        if "categoria" in sales.columns
        else {}
    )
    frames = []
    for sku, g in sales.groupby("sku", sort=True):
        per_day = g.groupby("data")["quantidade"].sum()
        full = pd.date_range(per_day.index.min(), end, freq="D")
        series = per_day.reindex(full, fill_value=0.0)
        frames.append(
            pd.DataFrame(
                {
                    "sku": sku,
                    "data": full,
                    "quantidade": series.to_numpy(dtype=float),
                    "categoria": categories.get(sku),
                }
            )
        )
    return pd.concat(frames, ignore_index=True)


def validate_continuity(daily: pd.DataFrame) -> None:
    """Exige série diária contínua (sem buracos) por SKU."""
    for sku, g in daily.groupby("sku"):
        diffs = g["data"].sort_values().diff().dropna()
        if len(diffs) and not (diffs == pd.Timedelta(days=1)).all():
            raise ValueError(f"Série do SKU {sku} não é diária contínua.")


def _calendar_columns(dates) -> dict:
    idx = pd.DatetimeIndex(dates)
    dow = np.asarray(idx.dayofweek)
    month = np.asarray(idx.month)
    cols = {f"dow_{i}": (dow == i).astype(float) for i in range(7)}
    cols["month_sin"] = np.sin(2 * np.pi * month / 12)
    cols["month_cos"] = np.cos(2 * np.pi * month / 12)
    cols["dom"] = np.asarray(idx.day).astype(float)
    return cols


def build_training_frame(daily: pd.DataFrame) -> pd.DataFrame:
    """Monta (sku, data, y, atributos...). Descarta os primeiros ``MIN_CONTEXT`` dias de cada SKU."""
    validate_continuity(daily)
    frames = []
    for sku, g in daily.sort_values(["sku", "data"]).groupby("sku", sort=True):
        y = g["quantidade"].astype(float).reset_index(drop=True)
        feat = pd.DataFrame({"sku": sku, "data": g["data"].to_numpy(), "y": y})
        for k in LAGS:
            feat[f"lag_{k}"] = y.shift(k)
        shifted = y.shift(1)
        for w in ROLL_WINDOWS:
            feat[f"roll_mean_{w}"] = shifted.rolling(w, min_periods=w).mean()
        cal = pd.DataFrame(_calendar_columns(feat["data"]))
        feat = pd.concat([feat, cal], axis=1)
        frames.append(feat.iloc[MIN_CONTEXT:])
    if not frames:
        return pd.DataFrame(columns=["sku", "data", "y", *FEATURE_COLUMNS])
    return pd.concat(frames, ignore_index=True)


def feature_matrix(histories: Sequence[np.ndarray], target_date) -> np.ndarray:
    """Atributos de inferência para ``target_date`` a partir de históricos anteriores a essa data."""
    cal = _calendar_columns([pd.Timestamp(target_date)])
    cal_vec = [cal[f"dow_{i}"][0] for i in range(7)] + [cal["month_sin"][0], cal["month_cos"][0], cal["dom"][0]]
    rows = []
    for h in histories:
        if len(h) < MIN_CONTEXT:
            raise ValueError(f"Histórico com {len(h)} dias; mínimo de {MIN_CONTEXT} para montar atributos.")
        row = [h[-k] for k in LAGS] + [h[-w:].mean() for w in ROLL_WINDOWS] + cal_vec
        rows.append(row)
    return np.asarray(rows, dtype=float)
