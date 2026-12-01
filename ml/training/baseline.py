"""Modelos de referência (baseline) — AS-07, Módulo 6.

Cada baseline é um *forecaster*: recebe os históricos (``dict sku -> array``),
a primeira data prevista e o horizonte, e devolve ``dict sku -> array`` de
previsões. Só enxergam dados anteriores ao primeiro dia previsto.
"""
from __future__ import annotations

import numpy as np


def naive_last(histories, first_date, horizon):
    """Repete a última observação."""
    return {sku: np.full(horizon, float(h[-1])) for sku, h in histories.items()}


def seasonal_naive_7(histories, first_date, horizon):
    """Repete a demanda do mesmo dia da semana (7 dias antes)."""
    out = {}
    for sku, h in histories.items():
        if len(h) < 7:
            out[sku] = np.full(horizon, float(np.mean(h)))
        else:
            out[sku] = np.array([h[-7 + (i % 7)] for i in range(horizon)], dtype=float)
    return out


def moving_average(window: int):
    def forecaster(histories, first_date, horizon):
        return {sku: np.full(horizon, float(np.mean(h[-window:]))) for sku, h in histories.items()}
    forecaster.__name__ = f"media_movel_{window}"
    return forecaster


def historical_mean(histories, first_date, horizon):
    """Média de todo o histórico disponível."""
    return {sku: np.full(horizon, float(np.mean(h))) for sku, h in histories.items()}


BASELINES = {
    "ingenuo_ultimo_valor": naive_last,
    "sazonal_ingenuo_7": seasonal_naive_7,
    "media_movel_7": moving_average(7),
    "media_movel_28": moving_average(28),
    "media_historica": historical_mean,
}
