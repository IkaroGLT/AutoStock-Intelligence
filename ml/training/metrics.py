"""Métricas de avaliação de previsão de demanda."""
from __future__ import annotations

import numpy as np


def mae(y_true, y_pred) -> float:
    y_true, y_pred = np.asarray(y_true, float), np.asarray(y_pred, float)
    if y_true.size == 0:
        return float("nan")
    return float(np.mean(np.abs(y_true - y_pred)))


def wape(y_true, y_pred) -> float:
    """Weighted Absolute Percentage Error = soma|erro| / soma(real). NaN se a soma real for 0."""
    y_true, y_pred = np.asarray(y_true, float), np.asarray(y_pred, float)
    denom = float(np.sum(np.abs(y_true)))
    if y_true.size == 0 or denom == 0.0:
        return float("nan")
    return float(np.sum(np.abs(y_true - y_pred)) / denom)


def bias(y_true, y_pred) -> float:
    """Viés relativo = (soma previsto - soma real) / soma real. Positivo = superestima."""
    y_true, y_pred = np.asarray(y_true, float), np.asarray(y_pred, float)
    denom = float(np.sum(np.abs(y_true)))
    if y_true.size == 0 or denom == 0.0:
        return float("nan")
    return float((np.sum(y_pred) - np.sum(y_true)) / denom)
