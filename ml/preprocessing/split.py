"""Separação cronológica treino / validação / teste (AS-07, Módulo 5).

Nunca há embaralhamento: os conjuntos são faixas contíguas de datas.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

import pandas as pd

from ml.config import TRAIN_FRACTION, VALID_FRACTION

MIN_DISTINCT_DATES = 120


@dataclass(frozen=True)
class TemporalSplit:
    start: pd.Timestamp
    train_end: pd.Timestamp
    valid_end: pd.Timestamp
    end: pd.Timestamp

    def to_dict(self) -> dict:
        d = asdict(self)
        return {k: v.strftime("%Y-%m-%d") for k, v in d.items()}


def temporal_split(daily: pd.DataFrame, train_fraction: float = TRAIN_FRACTION,
                   valid_fraction: float = VALID_FRACTION) -> TemporalSplit:
    if not (0 < train_fraction < 1 and 0 < valid_fraction < 1 and train_fraction + valid_fraction < 1):
        raise ValueError("Frações inválidas: use 0 < treino, validação e treino+validação < 1.")
    dates = pd.DatetimeIndex(sorted(daily["data"].unique()))
    n = len(dates)
    if n < MIN_DISTINCT_DATES:
        raise ValueError(f"Histórico insuficiente para treino: {n} datas (mínimo {MIN_DISTINCT_DATES}).")
    train_end = dates[int(n * train_fraction) - 1]
    valid_end = dates[int(n * (train_fraction + valid_fraction)) - 1]
    return TemporalSplit(start=dates[0], train_end=train_end, valid_end=valid_end, end=dates[-1])


def split_frame(frame: pd.DataFrame, split: TemporalSplit):
    """Divide um frame com coluna ``data`` em (treino, validação, teste)."""
    train = frame[frame["data"] <= split.train_end]
    valid = frame[(frame["data"] > split.train_end) & (frame["data"] <= split.valid_end)]
    test = frame[frame["data"] > split.valid_end]
    return train, valid, test
