"""Pipeline reproduzível de preparação dos dados (AS-07).

Uso, a partir da raiz do repositório (PowerShell)::

    py -m ml.preprocessing.build_dataset

Gera em ``ml/data/``: movimentações sintéticas brutas, demanda diária limpa
e relatório de qualidade. Com ``--raw arquivo.csv`` usa dados próprios (reais)
em vez dos sintéticos; nesse caso a natureza declarada passa a ser ``real``.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from ml.config import DAILY_CSV_NAME, DATA_DIR, QUALITY_REPORT_NAME, RAW_CSV_NAME
from ml.preprocessing.cleaning import clean_sales
from ml.preprocessing.features import aggregate_daily, validate_continuity
from ml.preprocessing.synthetic import generate_raw_movements


def build_daily_dataset(raw: pd.DataFrame, natureza_dados: str = "sintetica"):
    """Limpa as movimentações e devolve ``(demanda_diaria, relatorio)``."""
    sales, report = clean_sales(raw)
    if sales.empty:
        raise ValueError("Nenhuma venda válida após a limpeza; não é possível montar o dataset.")
    daily = aggregate_daily(sales)
    validate_continuity(daily)
    report["natureza_dados"] = natureza_dados
    report["frequencia"] = "diaria"
    report["linhas_demanda_diaria"] = int(len(daily))
    report["dias_sem_venda_preenchidos_com_zero"] = int((daily["quantidade"] == 0).sum())
    report["demanda_total_unidades"] = float(daily["quantidade"].sum())
    return daily, report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Prepara o dataset de demanda diária.")
    parser.add_argument("--raw", type=Path, default=None, help="CSV de movimentações reais (opcional).")
    parser.add_argument("--out-dir", type=Path, default=DATA_DIR)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args(argv)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    if args.raw is None:
        raw = generate_raw_movements(seed=args.seed)
        raw.to_csv(args.out_dir / RAW_CSV_NAME, index=False)
        nature = "sintetica"
    else:
        raw = pd.read_csv(args.raw)
        nature = "real"
    daily, report = build_daily_dataset(raw, natureza_dados=nature)
    daily.to_csv(args.out_dir / DAILY_CSV_NAME, index=False)
    (args.out_dir / QUALITY_REPORT_NAME).write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Dataset salvo em {args.out_dir} ({report['linhas_demanda_diaria']} linhas, natureza: {nature}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
