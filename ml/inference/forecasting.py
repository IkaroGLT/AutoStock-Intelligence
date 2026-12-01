"""Previsão recursiva multi-passo, compartilhada por avaliação e inferência.

Usar a MESMA função na avaliação e na API garante que o desempenho medido é o
desempenho entregue. Cada passo usa as previsões anteriores (já limitadas a >= 0)
como se fossem histórico.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ml.preprocessing.features import feature_matrix


def recursive_forecast(model, histories: dict, first_date, horizon: int) -> dict:
    """Prevê ``horizon`` dias a partir de ``first_date`` para cada SKU em ``histories``.

    Nunca retorna valores negativos. Lança ``ValueError`` se o modelo produzir valores não finitos.
    """
    if horizon < 1:
        raise ValueError("horizon deve ser >= 1.")
    skus = list(histories.keys())
    if not skus:
        return {}
    current = {s: np.asarray(histories[s], dtype=float).copy() for s in skus}
    outputs = {s: [] for s in skus}
    first = pd.Timestamp(first_date)
    for step in range(horizon):
        target = first + pd.Timedelta(days=step)
        X = feature_matrix([current[s] for s in skus], target)
        preds = np.asarray(model.predict(X), dtype=float)
        if preds.shape != (len(skus),) or not np.all(np.isfinite(preds)):
            raise ValueError("O modelo retornou previsões inválidas (não finitas ou com formato inesperado).")
        preds = np.clip(preds, 0.0, None)
        for s, p in zip(skus, preds):
            outputs[s].append(float(p))
            current[s] = np.append(current[s], p)
    return {s: np.asarray(v, dtype=float) for s, v in outputs.items()}


def make_model_forecaster(model):
    """Adapta um modelo treinado à interface de *forecaster* usada na avaliação."""
    def forecaster(histories, first_date, horizon):
        return recursive_forecast(model, histories, first_date, horizon)
    return forecaster
