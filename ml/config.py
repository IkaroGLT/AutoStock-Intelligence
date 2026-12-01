"""Configurações centrais do módulo de ML.

Todas as constantes que afetam dados, atributos e previsão ficam aqui para que
treino e inferência usem exatamente os mesmos valores.
"""
from __future__ import annotations

import os
from pathlib import Path

ML_DIR = Path(__file__).resolve().parent
REPO_ROOT = ML_DIR.parent
DATA_DIR = ML_DIR / "data"
DOCS_DIR = REPO_ROOT / "docs"


def models_dir() -> Path:
    """Diretório dos artefatos do modelo (pode ser sobrescrito por variável de ambiente)."""
    override = os.environ.get("AUTOSTOCK_MODEL_DIR")
    return Path(override) if override else ML_DIR / "models"


# Nomes dos arquivos de dados e artefatos
RAW_CSV_NAME = "movimentacoes_sinteticas.csv"
DAILY_CSV_NAME = "demanda_diaria.csv"
QUALITY_REPORT_NAME = "relatorio_qualidade.json"
MODEL_FILE_NAME = "demand_model.joblib"
METADATA_FILE_NAME = "demand_model.json"

# Previsão
HORIZON_DAYS = 7          # horizonte inicial avaliado
MAX_HORIZON_DAYS = 14     # limite aceito pela API (acima de 7 gera aviso)
MIN_HISTORY_DAYS = 28     # dias mínimos de histórico (contando do primeiro ao último dia)
MIN_SALES_DAYS = 5        # dias com venda > 0 mínimos no histórico

# Atributos
LAGS = (1, 7, 14)
ROLL_WINDOWS = (7, 28)
MIN_CONTEXT = max(max(LAGS), max(ROLL_WINDOWS))  # histórico necessário para montar atributos

# Treino
RANDOM_STATE = 42
TRAIN_FRACTION = 0.70
VALID_FRACTION = 0.15  # o restante (0.15) é teste

# Movimentações que representam demanda comercial
SALE_TYPES = ("VENDA",)
CANCELLED_STATUS = frozenset(
    {"CANCELADA", "CANCELADO", "ESTORNADA", "ESTORNADO", "INVALIDA", "INVALIDO"}
)
