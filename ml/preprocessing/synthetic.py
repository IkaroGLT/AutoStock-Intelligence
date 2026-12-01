
"""Gerador de movimentações SINTÉTICAS de estoque.

Os dados são artificiais e existem apenas para experimentação acadêmica
(AS-07/AS-08). Eles imitam um registro bruto de movimentações, incluindo
problemas reais de qualidade (duplicidades, cancelamentos, quantidades
inválidas, SKU ausente, datas malformadas e formatos de data mistos) para que a
etapa de limpeza seja exercitada. Também geramos entradas, ajustes, perdas e
transferências, que NÃO são demanda comercial.
"""
from __future__ import annotations

from datetime import date

import numpy as np
import pandas as pd

CATEGORIES = ("Alimentos", "Bebidas", "Limpeza", "Higiene")

# Fator semanal de demanda (segunda..domingo)
WEEKLY_FACTOR = np.array([0.90, 1.00, 1.00, 1.05, 1.20, 1.40, 0.70])

RAW_COLUMNS = [
    "movimentacao_id",
    "sku",
    "categoria",
    "tipo",
    "quantidade",
    "data",
    "status",
]


def generate_raw_movements(
    n_skus: int = 20,
    n_days: int = 730,
    end_date: str | None = None,
    seed: int = 42,
    include_noise: bool = True,
    return_truth: bool = False,
):
    """Gera movimentações brutas sintéticas.

    Quando ``end_date`` não é informado, utiliza a data atual.

    Com ``return_truth=True`` retorna também a demanda real (sem ruído),
    usada nos testes para provar que a limpeza recupera exatamente a
    demanda correta.
    """
    if n_skus < 1 or n_days < 1:
        raise ValueError("n_skus e n_days devem ser positivos.")

    rng = np.random.default_rng(seed)

    reference_date = (
        pd.Timestamp(end_date)
        if end_date is not None
        else pd.Timestamp(date.today())
    )

    dates = pd.date_range(
        end=reference_date,
        periods=n_days,
        freq="D",
    )

    skus = [f"SKU-{i + 1:03d}" for i in range(n_skus)]

    categories = {
        sku: CATEGORIES[i % len(CATEGORIES)]
        for i, sku in enumerate(skus)
    }

    base = rng.lognormal(
        mean=np.log(8.0),
        sigma=0.7,
        size=n_skus,
    )

    n_intermittent = max(1, n_skus // 7)

    base[:n_intermittent] = rng.uniform(
        0.5,
        1.0,
        size=n_intermittent,
    )

    t = np.arange(n_days)

    yearly = 1.0 + 0.2 * np.sin(
        2 * np.pi * np.asarray(dates.dayofyear) / 365.25
    )

    trend = 1.0 + 0.0004 * t

    weekly = WEEKLY_FACTOR[
        np.asarray(dates.dayofweek)
    ]

    lam = base[:, None] * (
        weekly * yearly * trend
    )[None, :]

    demand = rng.poisson(lam)

    date_str = np.asarray(dates.strftime("%Y-%m-%d"))

    rows = []
    mov_id = 0

    def next_id() -> str:
        nonlocal mov_id
        mov_id += 1
        return f"MOV-{mov_id:07d}"

    # Vendas: a demanda diária é dividida em 1 a 3 transações.
    for i, sku in enumerate(skus):
        for j in range(n_days):
            d = int(demand[i, j])

            if d == 0:
                continue

            k = (
                1
                if d == 1
                else int(rng.integers(1, min(d, 3) + 1))
            )

            parts = rng.multinomial(
                d - k,
                [1.0 / k] * k,
            ) + 1

            for quantity in parts:
                rows.append(
                    (
                        next_id(),
                        sku,
                        categories[sku],
                        "VENDA",
                        float(quantity),
                        date_str[j],
                        "CONFIRMADA",
                    )
                )

    sales = pd.DataFrame(
        rows,
        columns=RAW_COLUMNS,
    )

    # Outras movimentações (não são demanda).
    other = []

    for sku in skus:
        for tipo, prob, low, high in (
            ("ENTRADA", 1 / 14, 50, 200),
            ("AJUSTE", 1 / 60, -10, 10),
            ("PERDA", 1 / 90, 1, 8),
            ("TRANSFERENCIA", 1 / 45, 5, 30),
        ):
            hit = np.where(
                rng.random(n_days) < prob
            )[0]

            for j in hit:
                other.append(
                    (
                        next_id(),
                        sku,
                        categories[sku],
                        tipo,
                        float(rng.integers(low, high + 1)),
                        date_str[j],
                        "CONFIRMADA",
                    )
                )

    other_df = pd.DataFrame(
        other,
        columns=RAW_COLUMNS,
    )

    parts_list = [sales, other_df]

    if include_noise and len(sales) > 0:

        def sample(frac: float) -> pd.DataFrame:
            n = max(1, int(round(len(sales) * frac)))

            return sales.sample(
                n=n,
                random_state=int(
                    rng.integers(0, 2**31 - 1)
                ),
            ).copy()

        def with_new_ids(df: pd.DataFrame) -> pd.DataFrame:
            df = df.copy()
            df["movimentacao_id"] = [
                next_id() for _ in range(len(df))
            ]
            return df

        cancelled = with_new_ids(sample(0.02))
        cancelled["status"] = "CANCELADA"

        invalid_qty = with_new_ids(sample(0.005))
        invalid_qty["quantidade"] = rng.choice(
            [0.0, -1.0, -3.0],
            size=len(invalid_qty),
        )

        missing_qty = with_new_ids(sample(0.003))
        missing_qty["quantidade"] = np.nan

        missing_sku = with_new_ids(sample(0.003))
        missing_sku["sku"] = rng.choice(
            [None, "", "   "],
            size=len(missing_sku),
        )

        bad_date = with_new_ids(sample(0.002))
        bad_date["data"] = rng.choice(
            ["data-invalida", "2026-13-45", "31/02/2026"],
            size=len(bad_date),
        )

        duplicates = pd.concat(
            [
                sample(0.01),
                other_df.sample(
                    frac=0.01,
                    random_state=seed,
                ),
            ]
        )

        parts_list += [
            cancelled,
            invalid_qty,
            missing_qty,
            missing_sku,
            bad_date,
            duplicates,
        ]

    raw = pd.concat(
        parts_list,
        ignore_index=True,
    )

    if include_noise:
        legit = (
            (raw["tipo"] == "VENDA")
            & (raw["status"] == "CONFIRMADA")
            & raw["data"].str.fullmatch(r"\d{4}-\d{2}-\d{2}")
        )

        flip = legit & (
            rng.random(len(raw)) < 0.03
        )

        raw.loc[flip, "data"] = (
            pd.to_datetime(raw.loc[flip, "data"])
            .dt.strftime("%d/%m/%Y")
        )

    raw = raw.sample(
        frac=1.0,
        random_state=seed,
    ).reset_index(drop=True)

    if not return_truth:
        return raw

    truth = pd.DataFrame(
        {
            "sku": np.repeat(skus, n_days),
            "data": np.tile(dates.to_numpy(), n_skus),
            "quantidade": demand.reshape(-1).astype(float),
        }
    )

    return raw, truth
