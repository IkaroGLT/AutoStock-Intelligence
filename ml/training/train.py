"""Treinamento, avaliação e seleção do modelo de previsão de demanda (AS-08).

Uso, a partir da raiz do repositório (PowerShell)::

    py -m ml.training.train
    py -m ml.training.train --report docs/ml-avaliacao.md

Fluxo (tudo cronológico, sem embaralhar):
  1. Separa treino / validação / teste por datas.
  2. Treina cada candidato SOMENTE no treino.
  3. Escolhe baseline e modelo pelo WAPE na VALIDAÇÃO (janelas de 7 dias).
  4. Reajusta o modelo escolhido em treino+validação.
  5. Mede o resultado final no TESTE (nunca usado para escolher nada) contra o baseline.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression

from ml.config import (
    DAILY_CSV_NAME,
    DATA_DIR,
    DOCS_DIR,
    HORIZON_DAYS,
    LAGS,
    METADATA_FILE_NAME,
    MIN_CONTEXT,
    MIN_HISTORY_DAYS,
    MIN_SALES_DAYS,
    MODEL_FILE_NAME,
    RANDOM_STATE,
    ROLL_WINDOWS,
    TRAIN_FRACTION,
    VALID_FRACTION,
    models_dir,
)
from ml.inference.forecasting import make_model_forecaster
from ml.preprocessing.features import FEATURE_COLUMNS, build_training_frame, feature_matrix
from ml.preprocessing.split import TemporalSplit, split_frame, temporal_split
from ml.training.baseline import BASELINES
from ml.training.evaluation import evaluate_forecaster

MODEL_FAMILY_VERSION = "demand-v1"


def candidate_factories(seed: int, fast: bool = False) -> dict:
    """Candidatos de ML. ``fast`` reduz o tamanho dos modelos (usado nos testes)."""
    n_trees = 30 if fast else 200
    n_iter = 50 if fast else 200
    return {
        "regressao_linear": lambda: LinearRegression(),
        "random_forest": lambda: RandomForestRegressor(
            n_estimators=n_trees, min_samples_leaf=5, random_state=seed, n_jobs=1
        ),
        "hist_gradient_boosting": lambda: HistGradientBoostingRegressor(
            max_iter=n_iter, learning_rate=0.05, max_depth=6, random_state=seed
        ),
    }


@dataclass
class TrainingResult:
    model: object
    metadata: dict


def _fit(factory, frame: pd.DataFrame):
    model = factory()
    model.fit(frame[list(FEATURE_COLUMNS)].to_numpy(dtype=float), frame["y"].to_numpy(dtype=float))
    return model


def _score(metrics: dict) -> float:
    w = metrics.get("wape")
    return float("inf") if w is None else float(w)


def verify_no_leakage(daily: pd.DataFrame, frame: pd.DataFrame, split: TemporalSplit) -> dict:
    """Verificações automáticas de ausência de vazamento temporal."""
    train, valid, test = split_frame(frame, split)
    checks = {
        "treino_termina_antes_da_validacao": bool(train["data"].max() < valid["data"].min()),
        "validacao_termina_antes_do_teste": bool(valid["data"].max() < test["data"].min()),
        "conjuntos_nao_vazios": bool(len(train) and len(valid) and len(test)),
    }
    # Atributos de treino == atributos calculados só com o passado (amostra)
    sample = frame.sample(n=min(200, len(frame)), random_state=0)
    wide = daily.pivot(index="data", columns="sku", values="quantidade").sort_index()
    ok = True
    for _, row in sample.iterrows():
        past = wide[row["sku"]].loc[: row["data"] - pd.Timedelta(days=1)].dropna().to_numpy(float)
        expected = feature_matrix([past], row["data"])[0]
        got = row[list(FEATURE_COLUMNS)].to_numpy(dtype=float)
        if not np.allclose(expected, got, atol=1e-9):
            ok = False
            break
    checks["atributos_usam_apenas_passado"] = ok
    checks["todas_ok"] = bool(all(checks.values()))
    return checks


def run_training(daily: pd.DataFrame, *, seed: int = RANDOM_STATE, natureza_dados: str = "sintetica",
                 fast: bool = False, horizon: int = HORIZON_DAYS) -> TrainingResult:
    split = temporal_split(daily, TRAIN_FRACTION, VALID_FRACTION)
    frame = build_training_frame(daily)
    train, valid, _ = split_frame(frame, split)
    if len(train) == 0 or len(valid) == 0:
        raise ValueError("Dados insuficientes para treinar e validar.")
    trainval = frame[frame["data"] <= split.valid_end]

    # --- Baselines (não treinam; avaliados em validação e teste)
    base_valid = {n: evaluate_forecaster(f, daily, split.train_end, split.valid_end, horizon) for n, f in BASELINES.items()}
    base_test = {n: evaluate_forecaster(f, daily, split.valid_end, split.end, horizon) for n, f in BASELINES.items()}
    best_baseline = min(base_valid, key=lambda n: _score(base_valid[n]))

    # --- Candidatos treinados só no treino, comparados na validação
    factories = candidate_factories(seed, fast)
    cand_valid = {}
    for name, factory in factories.items():
        model = _fit(factory, train)
        cand_valid[name] = evaluate_forecaster(make_model_forecaster(model), daily, split.train_end, split.valid_end, horizon)
    best_name = min(cand_valid, key=lambda n: _score(cand_valid[n]))

    # --- Modelo final: reajustado em treino+validação e medido no teste
    final_model = _fit(factories[best_name], trainval)
    final_test = evaluate_forecaster(make_model_forecaster(final_model), daily, split.valid_end, split.end, horizon)
    baseline_test = base_test[best_baseline]
    beats = (
        final_test["wape"] is not None
        and baseline_test["wape"] is not None
        and final_test["wape"] < baseline_test["wape"]
    )

    fingerprint = hashlib.sha256(
        (daily.to_csv(index=False) + json.dumps([seed, horizon, list(FEATURE_COLUMNS), fast])).encode("utf-8")
    ).hexdigest()
    checks = verify_no_leakage(daily, frame, split)
    first_sale = daily.groupby("sku")["data"].min()

    metadata = {
        "versao_modelo": f"{MODEL_FAMILY_VERSION}-{fingerprint[:8]}",
        "treinado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "algoritmo": best_name,
        "parametros": {k: _jsonable(v) for k, v in final_model.get_params().items()},
        "semente": seed,
        "horizonte_dias": horizon,
        "atributos": list(FEATURE_COLUMNS),
        "lags": list(LAGS),
        "janelas_media_movel": list(ROLL_WINDOWS),
        "contexto_minimo_dias": MIN_CONTEXT,
        "historico_minimo_dias": MIN_HISTORY_DAYS,
        "dias_com_venda_minimos": MIN_SALES_DAYS,
        "natureza_dados": natureza_dados,
        "dados_sinteticos": natureza_dados != "real",
        "fingerprint_dados": fingerprint,
        "dados": {
            "n_skus": int(daily["sku"].nunique()),
            "n_linhas_demanda_diaria": int(len(daily)),
            "periodo": [split.start.strftime("%Y-%m-%d"), split.end.strftime("%Y-%m-%d")],
            "primeira_venda_mais_recente": first_sale.max().strftime("%Y-%m-%d"),
        },
        "divisao_temporal": {
            **split.to_dict(),
            "linhas_treino": int(len(train)),
            "linhas_validacao": int(len(valid)),
            "linhas_teste": int((frame["data"] > split.valid_end).sum()),
        },
        "verificacoes_vazamento": checks,
        "baselines": {"escolhido": best_baseline, "validacao": base_valid, "teste": base_test},
        "candidatos_validacao": cand_valid,
        "modelo_final_teste": final_test,
        "supera_baseline_no_teste": bool(beats),
        "justificativa_selecao": _justify(best_name, cand_valid, best_baseline, base_valid, final_test, baseline_test, beats),
        "ambiente": {"python": platform.python_version(), "scikit_learn": sklearn.__version__,
                     "pandas": pd.__version__, "numpy": np.__version__},
    }
    return TrainingResult(model=final_model, metadata=metadata)


def _pct(x):
    return "n/d" if x is None else f"{x * 100:.1f}%"


def _justify(best, cand_valid, base_name, base_valid, final_test, base_test, beats) -> str:
    text = (
        f"O candidato '{best}' teve o menor WAPE na validação ({_pct(cand_valid[best]['wape'])}). "
        f"O melhor baseline na validação foi '{base_name}' ({_pct(base_valid[base_name]['wape'])}). "
        f"No teste, o modelo final obteve WAPE {_pct(final_test['wape'])} contra {_pct(base_test['wape'])} do baseline. "
    )
    wt_m, wt_b = final_test.get("wape_total_horizonte"), base_test.get("wape_total_horizonte")
    if wt_m is not None and wt_b is not None:
        text += f"No total acumulado do horizonte, o WAPE foi {_pct(wt_m)} (modelo) contra {_pct(wt_b)} (baseline). "
    if beats:
        text += "O modelo supera o baseline no teste (WAPE diário)."
    else:
        text += ("O modelo NÃO supera o baseline no teste; o resultado é reportado como está e a API sinaliza "
                 "esse fato nas respostas.")
    return text


def _jsonable(v):
    if isinstance(v, (str, int, float, bool)) or v is None:
        return v
    return str(v)


def save_artifacts(result: TrainingResult, directory: Path | None = None) -> Path:
    directory = Path(directory) if directory else models_dir()
    directory.mkdir(parents=True, exist_ok=True)
    joblib.dump(result.model, directory / MODEL_FILE_NAME)
    (directory / METADATA_FILE_NAME).write_text(
        json.dumps(result.metadata, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return directory


def render_report(md: dict) -> str:
    """Gera o relatório de avaliação em Markdown a partir dos metadados."""
    def row(name, m):
        f = lambda x, d=3: "n/d" if x is None else f"{x:.{d}f}"
        return f"| {name} | {f(m['mae'])} | {_pct(m['wape'])} | {_pct(m['vies'])} | {_pct(m['wape_total_horizonte'])} |"

    head = "| Modelo | MAE | WAPE | Viés | WAPE do total 7d |\n|---|---|---|---|---|"
    ds, dv = md["dados"], md["divisao_temporal"]
    base = md["baselines"]
    lines = [
        "# Avaliação do modelo de previsão de demanda (AS-07 / AS-08)",
        "",
        f"> Gerado automaticamente por `py -m ml.training.train --report`. Versão do modelo: `{md['versao_modelo']}`.",
        "",
        "## Dados",
        f"- Natureza dos dados: **{md['natureza_dados']}**" + (" (sintéticos: NÃO representam vendas reais)" if md["dados_sinteticos"] else ""),
        f"- Produtos (SKU): {ds['n_skus']} | Linhas de demanda diária: {ds['n_linhas_demanda_diaria']}",
        f"- Período: {ds['periodo'][0]} a {ds['periodo'][1]}",
        "",
        "## Divisão cronológica",
        f"- Treino: {dv['start']} a {dv['train_end']} ({dv['linhas_treino']} linhas)",
        f"- Validação: após {dv['train_end']} até {dv['valid_end']} ({dv['linhas_validacao']} linhas)",
        f"- Teste: após {dv['valid_end']} até {dv['end']} ({dv['linhas_teste']} linhas)",
        "",
        "## Baselines (janelas de 7 dias)",
        "Validação:", "", head,
        *[row(n, m) for n, m in base["validacao"].items()],
        "", "Teste:", "", head,
        *[row(n, m) for n, m in base["teste"].items()],
        "", f"Baseline escolhido (menor WAPE na validação): **{base['escolhido']}**.",
        "", "## Candidatos de ML (treinados só no treino, avaliados na validação)", "", head,
        *[row(n, m) for n, m in md["candidatos_validacao"].items()],
        "", f"Modelo escolhido: **{md['algoritmo']}**.",
        "", "## Resultado final no teste", "", head,
        row(f"{md['algoritmo']} (final)", md["modelo_final_teste"]),
        row(f"{base['escolhido']} (baseline)", base["teste"][base["escolhido"]]),
        "", md["justificativa_selecao"],
        "", "## Verificações de vazamento temporal",
        *[f"- {k}: {'OK' if v else 'FALHOU'}" for k, v in md["verificacoes_vazamento"].items()],
        "", "## Limitações",
        "- Dados sintéticos: o desempenho real dependerá de vendas reais.",
        "- Dias sem venda são tratados como demanda 0; rupturas de estoque podem subestimar a demanda verdadeira.",
        "- Não há variáveis externas (preço, promoção, feriados, clima).",
        "- A previsão é recursiva: o erro tende a crescer com o horizonte.",
        "- A previsão é uma estimativa, não uma garantia de venda.",
        "",
    ]
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Treina e avalia o modelo de previsão de demanda.")
    parser.add_argument("--daily", type=Path, default=DATA_DIR / DAILY_CSV_NAME)
    parser.add_argument("--models-dir", type=Path, default=None)
    parser.add_argument("--report", type=Path, default=None, help="Caminho do relatório Markdown (opcional).")
    parser.add_argument("--seed", type=int, default=RANDOM_STATE)
    parser.add_argument("--nature", default="sintetica", choices=["sintetica", "real", "mista"])
    args = parser.parse_args(argv)

    if not args.daily.exists():
        from ml.preprocessing.build_dataset import main as build_main
        print("Dataset não encontrado; gerando dados sintéticos...")
        build_main(["--out-dir", str(args.daily.parent), "--seed", str(args.seed)])
    daily = pd.read_csv(args.daily, parse_dates=["data"])
    result = run_training(daily, seed=args.seed, natureza_dados=args.nature)
    out = save_artifacts(result, args.models_dir)
    md = result.metadata
    print(f"Modelo '{md['algoritmo']}' ({md['versao_modelo']}) salvo em {out}")
    print(md["justificativa_selecao"])
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(render_report(md), encoding="utf-8")
        print(f"Relatório escrito em {args.report}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
