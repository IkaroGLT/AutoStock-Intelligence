"""Limpeza das movimentações e separação da demanda comercial (AS-07, Módulo 2).

Regras aplicadas, em ordem (cada linha é contada em apenas UMA categoria):

1. Duplicadas: mesmo ``movimentacao_id`` (ou linha idêntica, se não houver id).
2. Não é venda: entradas, ajustes, perdas, transferências etc. NÃO são demanda.
3. Canceladas/inválidas pelo campo ``status``.
4. SKU ausente ou vazio.
5. Data inválida ou ausente (aceita ISO ``aaaa-mm-dd`` e ``dd/mm/aaaa``).
6. Quantidade ausente, não numérica ou infinita.
7. Quantidade menor ou igual a zero.

Outliers de quantidade são apenas SINALIZADOS no relatório, nunca removidos.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ml.config import CANCELLED_STATUS, SALE_TYPES

REQUIRED_COLUMNS = ("sku", "tipo", "quantidade", "data")


def parse_dates(series: pd.Series) -> pd.Series:
    """Converte datas para ``datetime64`` (sem hora). Valores inválidos viram NaT."""
    if pd.api.types.is_datetime64_any_dtype(series):
        return series.dt.normalize()
    text = series.astype("string").str.strip()
    parsed = pd.to_datetime(text, format="ISO8601", errors="coerce")
    brazilian = text.str.fullmatch(r"\d{2}/\d{2}/\d{4}").fillna(False).astype(bool)
    if brazilian.any():
        fallback = pd.to_datetime(text.where(brazilian), format="%d/%m/%Y", errors="coerce")
        parsed = parsed.fillna(fallback)
    return parsed.dt.normalize()


def _normalize_text(series: pd.Series) -> pd.Series:
    return series.map(lambda v: "" if pd.isna(v) else str(v).strip().upper())


def clean_sales(raw: pd.DataFrame, sale_types=SALE_TYPES):
    """Retorna ``(vendas_limpas, relatorio)``.

    ``vendas_limpas`` tem as colunas: movimentacao_id, sku, categoria, data, quantidade.
    """
    missing = [c for c in REQUIRED_COLUMNS if c not in raw.columns]
    if missing:
        raise ValueError(f"Colunas obrigatórias ausentes: {missing}")

    df = raw.copy().reset_index(drop=True)
    report: dict = {"linhas_brutas": int(len(df))}

    # 1) Duplicadas
    dup = pd.Series(False, index=df.index)
    if "movimentacao_id" in df.columns:
        has_id = df["movimentacao_id"].notna()
        if has_id.any():
            dup.loc[has_id] = df.loc[has_id].duplicated(subset=["movimentacao_id"], keep="first")
        if (~has_id).any():
            dup.loc[~has_id] = df.loc[~has_id].duplicated(keep="first")
    else:
        dup = df.duplicated(keep="first")
    report["duplicadas_removidas"] = int(dup.sum())
    df = df.loc[~dup].copy()

    # 2) Separação venda x demais operações
    df["tipo"] = _normalize_text(df["tipo"])
    is_sale = df["tipo"].isin([t.upper() for t in sale_types])
    other = df.loc[~is_sale, "tipo"].replace("", "(AUSENTE)")
    report["nao_venda_total"] = int((~is_sale).sum())
    report["nao_venda_por_tipo"] = {str(k): int(v) for k, v in other.value_counts().items()}
    df = df.loc[is_sale].copy()

    # 3) Canceladas / inválidas
    if "status" in df.columns:
        status = _normalize_text(df["status"])
        cancelled = status.isin(CANCELLED_STATUS)
    else:
        cancelled = pd.Series(False, index=df.index)
    report["canceladas_removidas"] = int(cancelled.sum())
    df = df.loc[~cancelled].copy()

    # 4) SKU
    df["sku"] = _normalize_text(df["sku"])
    bad_sku = df["sku"] == ""
    report["sku_ausente_removidas"] = int(bad_sku.sum())
    df = df.loc[~bad_sku].copy()

    # 5) Data
    df["data"] = parse_dates(df["data"])
    bad_date = df["data"].isna()
    report["data_invalida_removidas"] = int(bad_date.sum())
    df = df.loc[~bad_date].copy()

    # 6) Quantidade ausente / não numérica / infinita
    qty = pd.to_numeric(df["quantidade"], errors="coerce").astype(float)
    bad_qty = ~np.isfinite(qty)
    report["quantidade_ausente_removidas"] = int(bad_qty.sum())
    df = df.loc[~bad_qty].copy()
    qty = qty.loc[~bad_qty]

    # 7) Quantidade <= 0
    non_positive = qty <= 0
    report["quantidade_invalida_removidas"] = int(non_positive.sum())
    df = df.loc[~non_positive].copy()
    df["quantidade"] = qty.loc[~non_positive]

    if "categoria" not in df.columns:
        df["categoria"] = None
    if "movimentacao_id" not in df.columns:
        df["movimentacao_id"] = None
    df = df[["movimentacao_id", "sku", "categoria", "data", "quantidade"]].reset_index(drop=True)

    # Outliers (apenas sinalização)
    if len(df) > 0:
        q1, q3 = df["quantidade"].quantile([0.25, 0.75])
        limit = q3 + 3.0 * (q3 - q1)
        report["quantidade_outliers_sinalizados"] = int((df["quantidade"] > limit).sum())
    else:
        report["quantidade_outliers_sinalizados"] = 0

    removed = (
        report["duplicadas_removidas"]
        + report["nao_venda_total"]
        + report["canceladas_removidas"]
        + report["sku_ausente_removidas"]
        + report["data_invalida_removidas"]
        + report["quantidade_ausente_removidas"]
        + report["quantidade_invalida_removidas"]
    )
    report["linhas_vendas_validas"] = int(len(df))
    report["balanco_ok"] = bool(report["linhas_brutas"] == removed + report["linhas_vendas_validas"])
    report["periodo_inicio"] = None if df.empty else df["data"].min().strftime("%Y-%m-%d")
    report["periodo_fim"] = None if df.empty else df["data"].max().strftime("%Y-%m-%d")
    report["n_skus"] = int(df["sku"].nunique())
    return df, report
