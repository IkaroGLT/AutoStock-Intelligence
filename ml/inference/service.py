"""Serviço de inferência de demanda (AS-08, Módulo 4)."""
from __future__ import annotations

import json
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Optional

import joblib
import numpy as np
import pandas as pd

from ml.config import (
    HORIZON_DAYS,
    MAX_HORIZON_DAYS,
    METADATA_FILE_NAME,
    MIN_HISTORY_DAYS,
    MIN_SALES_DAYS,
    MODEL_FILE_NAME,
    models_dir,
)
from ml.inference.forecasting import recursive_forecast
from ml.preprocessing.features import FEATURE_COLUMNS

STALE_HISTORY_DAYS = 7


class ForecastError(Exception):
    """Erro base do serviço de previsão. ``codigo`` é estável para uso pela API/frontend."""
    codigo = "ERRO_PREVISAO"

    def __init__(self, mensagem: str, **detalhes):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.detalhes = detalhes


class ModelNotAvailableError(ForecastError):
    codigo = "MODELO_INDISPONIVEL"


class InsufficientHistoryError(ForecastError):
    codigo = "HISTORICO_INSUFICIENTE"


class InvalidHorizonError(ForecastError):
    codigo = "HORIZONTE_INVALIDO"


class InferenceFailedError(ForecastError):
    codigo = "FALHA_INFERENCIA"


def normalize_history(sales: pd.Series) -> pd.Series:
    """Série diária contínua (dias ausentes = 0), do primeiro ao último dia informado."""
    if sales is None or len(sales) == 0:
        raise InsufficientHistoryError("Produto sem histórico de vendas.", dias_historico=0,
                                       dias_minimos=MIN_HISTORY_DAYS)
    s = pd.Series(np.asarray(sales, dtype=float), index=pd.to_datetime(sales.index)).sort_index()
    s.index = s.index.normalize()
    s = s.groupby(level=0).sum()
    s = s.clip(lower=0.0)
    full = pd.date_range(s.index.min(), s.index.max(), freq="D")
    return s.reindex(full, fill_value=0.0)


class ForecastService:
    def __init__(self, model, metadata: dict):
        self.model = model
        self.metadata = metadata

    @classmethod
    def load(cls, directory: Optional[Path] = None) -> "ForecastService":
        directory = Path(directory) if directory else models_dir()
        model_path, meta_path = directory / MODEL_FILE_NAME, directory / METADATA_FILE_NAME
        if not model_path.exists() or not meta_path.exists():
            raise ModelNotAvailableError(
                "Modelo de previsão não encontrado. Execute: py -m ml.training.train", diretorio=str(directory)
            )
        try:
            metadata = json.loads(meta_path.read_text(encoding="utf-8"))
            model = joblib.load(model_path)
        except Exception as exc:  # arquivo corrompido, versão incompatível etc.
            raise ModelNotAvailableError(f"Não foi possível carregar o modelo: {exc}") from exc
        if metadata.get("atributos") != list(FEATURE_COLUMNS):
            raise ModelNotAvailableError(
                "O modelo salvo é incompatível com os atributos atuais. Treine novamente: py -m ml.training.train"
            )
        return cls(model, metadata)

    @property
    def versao(self) -> str:
        return str(self.metadata.get("versao_modelo", "desconhecida"))

    def predict(self, produto_id, sales: pd.Series, horizon: int = HORIZON_DAYS, today: Optional[date] = None) -> dict:
        if not isinstance(horizon, (int, np.integer)) or isinstance(horizon, bool) or not (1 <= horizon <= MAX_HORIZON_DAYS):
            raise InvalidHorizonError(
                f"Horizonte deve ser um inteiro entre 1 e {MAX_HORIZON_DAYS} dias.", maximo=MAX_HORIZON_DAYS
            )
        history = normalize_history(sales)
        span_days = len(history)
        sales_days = int((history > 0).sum())
        if span_days < MIN_HISTORY_DAYS or sales_days < MIN_SALES_DAYS:
            raise InsufficientHistoryError(
                f"Histórico insuficiente: {span_days} dias ({sales_days} com venda); "
                f"mínimo de {MIN_HISTORY_DAYS} dias com pelo menos {MIN_SALES_DAYS} dias com venda.",
                dias_historico=span_days, dias_com_venda=sales_days,
                dias_minimos=MIN_HISTORY_DAYS, dias_com_venda_minimos=MIN_SALES_DAYS,
            )
        last_day = history.index[-1]
        first_forecast = last_day + pd.Timedelta(days=1)
        try:
            result = recursive_forecast(self.model, {"_": history.to_numpy(dtype=float)}, first_forecast, int(horizon))
            values = result["_"]
        except Exception as exc:
            raise InferenceFailedError("Falha ao gerar a previsão.", causa=type(exc).__name__) from exc
        if values.shape != (int(horizon),) or not np.all(np.isfinite(values)) or np.any(values < 0):
            raise InferenceFailedError("O modelo produziu valores inválidos.")
        values = np.round(values, 2)

        warnings = []
        if self.metadata.get("dados_sinteticos"):
            warnings.append("Modelo treinado com dados sintéticos: a previsão é apenas demonstrativa.")
        if not self.metadata.get("supera_baseline_no_teste", True):
            warnings.append("O modelo não superou o baseline simples na avaliação de teste.")
        if horizon > int(self.metadata.get("horizonte_dias", HORIZON_DAYS)):
            warnings.append("Horizonte acima do avaliado (7 dias): a incerteza é maior.")
        ref_today = today or datetime.now(timezone.utc).date()
        if (pd.Timestamp(ref_today) - last_day).days > STALE_HISTORY_DAYS:
            warnings.append(f"O histórico termina em {last_day.date()}; pode estar desatualizado.")
        if sales_days < 30:
            warnings.append("Poucos dias com venda no histórico; a estimativa é menos confiável.")
        warnings.append("Os valores são estimativas, não vendas garantidas.")

        return {
            "produto_id": str(produto_id),
            "horizonte_dias": int(horizon),
            "previsoes": [
                {"data": (first_forecast + pd.Timedelta(days=i)).strftime("%Y-%m-%d"), "quantidade_estimada": float(v)}
                for i, v in enumerate(values)
            ],
            "total_estimado": float(round(float(values.sum()), 2)),
            "versao_modelo": self.versao,
            "algoritmo": self.metadata.get("algoritmo"),
            "gerado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "ultima_data_historico": last_day.strftime("%Y-%m-%d"),
            "dados_sinteticos": bool(self.metadata.get("dados_sinteticos", True)),
            "avisos": warnings,
        }
