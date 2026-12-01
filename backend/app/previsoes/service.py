
"""Serviços de integração entre ML, produtos e estoque."""

import sys
from functools import lru_cache
from pathlib import Path

import pandas as pd

# Permite importar o módulo ml quando a API é iniciada
# a partir da pasta backend.
REPO_ROOT = Path(__file__).resolve().parents[3]

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.db.connection import connect

from ml.config import DATA_DIR, DAILY_CSV_NAME, models_dir
from ml.inference.replenishment import avaliar_reposicao
from ml.inference.service import (
    ForecastError,
    ForecastService,
)


class DatasetNotAvailableError(Exception):
    """Dataset diário de demanda indisponível."""


class ProdutoNaoEncontradoError(Exception):
    """Produto inexistente ou inativo."""


class ProdutoSemAssociacaoError(Exception):
    """Produto sem SKU demonstrativo associado."""


@lru_cache(maxsize=1)
def _carregar_modelo():
    """Carrega o modelo treinado uma única vez."""

    return ForecastService.load(directory=models_dir())


@lru_cache(maxsize=1)
def _carregar_dataset():
    """Carrega o histórico diário utilizado pelo modelo."""

    caminho = DATA_DIR / DAILY_CSV_NAME

    if not caminho.exists():
        raise DatasetNotAvailableError(
            "Dataset de demanda não encontrado."
        )

    try:
        dados = pd.read_csv(caminho)
    except Exception as erro:
        raise DatasetNotAvailableError(
            "Não foi possível carregar o dataset de demanda."
        ) from erro

    colunas_obrigatorias = {
        "sku",
        "data",
        "quantidade",
    }

    if not colunas_obrigatorias.issubset(dados.columns):
        raise DatasetNotAvailableError(
            "O dataset não possui as colunas necessárias."
        )

    if dados.empty:
        raise DatasetNotAvailableError(
            "O dataset de demanda está vazio."
        )

    dados = dados.copy()

    dados["sku"] = (
        dados["sku"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    dados["data"] = pd.to_datetime(
        dados["data"],
        errors="coerce",
    )

    dados["quantidade"] = pd.to_numeric(
        dados["quantidade"],
        errors="coerce",
    )

    dados = dados.dropna(
        subset=["sku", "data", "quantidade"]
    )

    return dados


def _listar_produtos_com_associacao():
    """
    Associa os cinco primeiros produtos cadastrados
    aos cinco primeiros SKUs sintéticos.

    A ordenação considera também produtos inativos,
    mantendo a associação estável.
    """

    con = connect()

    try:
        registros = con.execute(
            """
            SELECT
                p.id,
                p.sku,
                p.nome,
                p.categoria,
                p.ativo,
                e.quantidade_atual,
                e.estoque_minimo
            FROM produtos p
            LEFT JOIN estoque e
                ON e.produto_id = p.id
            ORDER BY p.id ASC
            """
        ).fetchall()

        produtos = []

        for indice, registro in enumerate(registros):
            if indice >= 5:
                break

            produto = dict(registro)

            produto["sku_modelo"] = (
                f"SKU-{indice + 1:03d}"
            )

            if produto["ativo"]:
                produtos.append(produto)

        return produtos

    finally:
        con.close()


def _obter_historico(sku_modelo):
    """Obtém a série diária de demanda de um SKU."""

    dados = _carregar_dataset()

    historico = dados.loc[
        dados["sku"] == sku_modelo,
        ["data", "quantidade"],
    ].copy()

    if historico.empty:
        return pd.Series(dtype=float)

    historico = (
        historico
        .groupby("data")["quantidade"]
        .sum()
        .sort_index()
    )

    return historico


def _gerar_previsao(produto, dias, modelo):
    """Gera previsão e avaliação indicativa de reposição."""

    sku_modelo = produto["sku_modelo"]

    historico = _obter_historico(sku_modelo)

    previsao = modelo.predict(
        produto_id=sku_modelo,
        sales=historico,
        horizon=dias,
    )

    reposicao = avaliar_reposicao(
        estoque_atual=produto["quantidade_atual"],
        estoque_minimo=produto["estoque_minimo"],
        demanda_prevista=previsao["total_estimado"],
        horizonte_dias=dias,
    )

    return {
        "produto": {
            "id": produto["id"],
            "sku": produto["sku"],
            "nome": produto["nome"],
            "categoria": produto["categoria"],
        },
        "associacao_demonstrativa": {
            "sku_modelo": sku_modelo,
            "descricao": (
                "SKU sintético associado ao produto "
                "para fins de demonstração acadêmica."
            ),
        },
        "dados_sinteticos": True,
        "estoque": {
            "quantidade_atual": produto["quantidade_atual"],
            "estoque_minimo": produto["estoque_minimo"],
        },
        "previsao": previsao,
        "reposicao": reposicao,
    }


def listar_previsoes(dias=7):
    """Lista previsões para os produtos com associação demonstrativa."""

    modelo = _carregar_modelo()

    # Valida a disponibilidade do dataset antes de percorrer produtos.
    _carregar_dataset()

    produtos = _listar_produtos_com_associacao()

    resultados = []

    for produto in produtos:
        try:
            resultado = _gerar_previsao(
                produto=produto,
                dias=dias,
                modelo=modelo,
            )

            resultados.append(resultado)

        except ForecastError as erro:
            resultados.append({
                "produto": {
                    "id": produto["id"],
                    "sku": produto["sku"],
                    "nome": produto["nome"],
                    "categoria": produto["categoria"],
                },
                "associacao_demonstrativa": {
                    "sku_modelo": produto["sku_modelo"],
                },
                "dados_sinteticos": True,
                "previsao_disponivel": False,
                "erro": {
                    "codigo": erro.codigo,
                    "mensagem": erro.mensagem,
                    "detalhes": erro.detalhes,
                },
            })

    return {
        "total_produtos": len(resultados),
        "horizonte_dias": dias,
        "dados_sinteticos": True,
        "avisos": [
            "Os dados utilizados são sintéticos.",
            "As previsões são demonstrativas.",
            "A associação entre produtos e SKUs é artificial.",
            "A reposição é indicativa e não realiza compras automáticas.",
        ],
        "resultados": resultados,
    }


def obter_previsao(produto_id, dias=7):
    """Obtém a previsão de um produto específico."""

    produtos = _listar_produtos_com_associacao()

    produto = next(
        (
            item
            for item in produtos
            if item["id"] == produto_id
        ),
        None,
    )

    if produto is None:
        raise ProdutoNaoEncontradoError(
            "Produto não encontrado ou inativo."
        )

    modelo = _carregar_modelo()
    _carregar_dataset()

    return _gerar_previsao(
        produto=produto,
        dias=dias,
        modelo=modelo,
    )
