"""Testes unitários da integração de previsões com produtos, estoque e ML."""

import pandas as pd
import pytest

from app.db.connection import connect
from app.db.init_db import initialize
from app.previsoes import service as previsoes_service
from ml.inference.service import ForecastError


@pytest.fixture
def banco_previsoes(tmp_path, monkeypatch):
    """Cria um banco isolado para os testes de previsão."""
    db_path = tmp_path / "previsoes_test.db"
    initialize(db_path)

    monkeypatch.setattr(
        previsoes_service,
        "connect",
        lambda: connect(db_path),
    )

    yield db_path


def criar_produto(
    db_path,
    *,
    sku="PROD-001",
    nome="Produto teste",
    ativo=1,
    quantidade=10,
    minimo=3,
):
    con = connect(db_path)

    try:
        cursor = con.execute(
            """
            INSERT INTO produtos (sku, nome, categoria, ativo)
            VALUES (?, ?, 'Testes', ?)
            """,
            (sku, nome, ativo),
        )

        produto_id = cursor.lastrowid

        con.execute(
            """
            INSERT INTO estoque (
                produto_id,
                quantidade_atual,
                estoque_minimo
            )
            VALUES (?, ?, ?)
            """,
            (produto_id, quantidade, minimo),
        )

        con.commit()
        return produto_id

    finally:
        con.close()


def dataset_valido():
    return pd.DataFrame(
        {
            "sku": [
                "SKU-001",
                "SKU-001",
                "SKU-001",
                "SKU-002",
            ],
            "data": [
                "2026-01-01",
                "2026-01-01",
                "2026-01-03",
                "2026-01-02",
            ],
            "quantidade": [2, 3, 4, 1],
        }
    )


class ModeloFake:
    def predict(self, *, produto_id, sales, horizon):
        return {
            "produto_id": produto_id,
            "horizonte_dias": horizon,
            "total_estimado": 5.0,
            "previsoes": [],
        }


def test_carregar_dataset_arquivo_inexistente(tmp_path, monkeypatch):
    monkeypatch.setattr(previsoes_service, "DATA_DIR", tmp_path)
    monkeypatch.setattr(
        previsoes_service,
        "DAILY_CSV_NAME",
        "ausente.csv",
    )

    previsoes_service._carregar_dataset.cache_clear()

    with pytest.raises(
        previsoes_service.DatasetNotAvailableError,
        match="não encontrado",
    ):
        previsoes_service._carregar_dataset()

    previsoes_service._carregar_dataset.cache_clear()


def test_carregar_dataset_falha_de_leitura(tmp_path, monkeypatch):
    arquivo = tmp_path / "daily.csv"
    arquivo.write_text("conteudo", encoding="utf-8")

    monkeypatch.setattr(previsoes_service, "DATA_DIR", tmp_path)
    monkeypatch.setattr(
        previsoes_service,
        "DAILY_CSV_NAME",
        "daily.csv",
    )

    monkeypatch.setattr(
        previsoes_service.pd,
        "read_csv",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            OSError("falha simulada")
        ),
    )

    previsoes_service._carregar_dataset.cache_clear()

    with pytest.raises(
        previsoes_service.DatasetNotAvailableError,
        match="carregar",
    ):
        previsoes_service._carregar_dataset()

    previsoes_service._carregar_dataset.cache_clear()


def test_carregar_dataset_rejeita_colunas_ausentes(
    tmp_path,
    monkeypatch,
):
    (tmp_path / "daily.csv").write_text(
        "sku,data\nSKU-001,2026-01-01\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(previsoes_service, "DATA_DIR", tmp_path)
    monkeypatch.setattr(
        previsoes_service,
        "DAILY_CSV_NAME",
        "daily.csv",
    )

    previsoes_service._carregar_dataset.cache_clear()

    with pytest.raises(
        previsoes_service.DatasetNotAvailableError,
        match="colunas",
    ):
        previsoes_service._carregar_dataset()

    previsoes_service._carregar_dataset.cache_clear()


def test_carregar_dataset_rejeita_arquivo_vazio(
    tmp_path,
    monkeypatch,
):
    (tmp_path / "daily.csv").write_text(
        "sku,data,quantidade\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(previsoes_service, "DATA_DIR", tmp_path)
    monkeypatch.setattr(
        previsoes_service,
        "DAILY_CSV_NAME",
        "daily.csv",
    )

    previsoes_service._carregar_dataset.cache_clear()

    with pytest.raises(
        previsoes_service.DatasetNotAvailableError,
        match="vazio",
    ):
        previsoes_service._carregar_dataset()

    previsoes_service._carregar_dataset.cache_clear()


def test_carregar_dataset_normaliza_e_descarta_linhas_invalidas(
    tmp_path,
    monkeypatch,
):
    (tmp_path / "daily.csv").write_text(
        "sku,data,quantidade\n"
        " sku-001 ,2026-01-01,2\n"
        "SKU-002,data-invalida,3\n"
        "SKU-003,2026-01-03,valor-invalido\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(previsoes_service, "DATA_DIR", tmp_path)
    monkeypatch.setattr(
        previsoes_service,
        "DAILY_CSV_NAME",
        "daily.csv",
    )

    previsoes_service._carregar_dataset.cache_clear()

    dados = previsoes_service._carregar_dataset()

    assert len(dados) == 1
    assert dados.iloc[0]["sku"] == "SKU-001"
    assert dados.iloc[0]["quantidade"] == 2
    assert pd.Timestamp(dados.iloc[0]["data"]) == pd.Timestamp(
        "2026-01-01"
    )

    previsoes_service._carregar_dataset.cache_clear()


def test_listar_produtos_com_associacao_limita_a_cinco_e_preserva_indice(
    banco_previsoes,
):
    ids = []

    for indice in range(1, 7):
        ids.append(
            criar_produto(
                banco_previsoes,
                sku=f"PROD-{indice:03d}",
                nome=f"Produto {indice}",
                ativo=0 if indice == 2 else 1,
            )
        )

    produtos = previsoes_service._listar_produtos_com_associacao()

    assert [produto["id"] for produto in produtos] == [
        ids[0],
        ids[2],
        ids[3],
        ids[4],
    ]

    assert [
        produto["sku_modelo"] for produto in produtos
    ] == [
        "SKU-001",
        "SKU-003",
        "SKU-004",
        "SKU-005",
    ]


def test_listar_produtos_sem_registros_retorna_lista_vazia(
    banco_previsoes,
):
    assert previsoes_service._listar_produtos_com_associacao() == []


def test_obter_historico_agrega_datas_e_ordena(monkeypatch):
    monkeypatch.setattr(
        previsoes_service,
        "_carregar_dataset",
        lambda: dataset_valido(),
    )

    historico = previsoes_service._obter_historico("SKU-001")

    datas = [
        pd.Timestamp(data).strftime("%Y-%m-%d")
        for data in historico.index
    ]

    assert datas == [
        "2026-01-01",
        "2026-01-03",
    ]

    assert historico.tolist() == [5, 4]


def test_obter_historico_sem_registros_retorna_serie_vazia(
    monkeypatch,
):
    monkeypatch.setattr(
        previsoes_service,
        "_carregar_dataset",
        lambda: dataset_valido(),
    )

    historico = previsoes_service._obter_historico(
        "SKU-INEXISTENTE"
    )

    assert historico.empty


def test_gerar_previsao_retorna_dados_e_reposicao(monkeypatch):
    monkeypatch.setattr(
        previsoes_service,
        "_carregar_dataset",
        lambda: dataset_valido(),
    )

    produto = {
        "id": 1,
        "sku": "PROD-001",
        "nome": "Produto teste",
        "categoria": "Testes",
        "sku_modelo": "SKU-001",
        "quantidade_atual": 10,
        "estoque_minimo": 3,
    }

    resultado = previsoes_service._gerar_previsao(
        produto=produto,
        dias=7,
        modelo=ModeloFake(),
    )

    assert resultado["produto"]["id"] == 1

    assert (
        resultado["associacao_demonstrativa"]["sku_modelo"]
        == "SKU-001"
    )

    assert resultado["dados_sinteticos"] is True

    assert resultado["previsao"]["total_estimado"] == 5.0

    assert resultado["reposicao"]["status"] == "OK"


def test_listar_previsoes_retorna_resultados_e_avisos(
    banco_previsoes,
    monkeypatch,
):
    criar_produto(banco_previsoes)

    monkeypatch.setattr(
        previsoes_service,
        "_carregar_modelo",
        lambda: ModeloFake(),
    )

    monkeypatch.setattr(
        previsoes_service,
        "_carregar_dataset",
        lambda: dataset_valido(),
    )

    resultado = previsoes_service.listar_previsoes(dias=7)

    assert resultado["total_produtos"] == 1
    assert resultado["horizonte_dias"] == 7
    assert resultado["dados_sinteticos"] is True
    assert len(resultado["avisos"]) == 4

    assert (
        resultado["resultados"][0]["previsao"]["total_estimado"]
        == 5.0
    )


def test_listar_previsoes_isola_erro_de_um_produto(
    banco_previsoes,
    monkeypatch,
):
    criar_produto(
        banco_previsoes,
        sku="PROD-001",
        nome="Produto A",
    )

    criar_produto(
        banco_previsoes,
        sku="PROD-002",
        nome="Produto B",
    )

    class ModeloComFalhaIndividual:
        def predict(self, *, produto_id, sales, horizon):
            if produto_id == "SKU-001":
                raise ForecastError(
                    "Histórico insuficiente",
                    dias_historico=2,
                )

            return {
                "produto_id": produto_id,
                "total_estimado": 2.0,
            }

    monkeypatch.setattr(
        previsoes_service,
        "_carregar_modelo",
        lambda: ModeloComFalhaIndividual(),
    )

    monkeypatch.setattr(
        previsoes_service,
        "_carregar_dataset",
        lambda: dataset_valido(),
    )

    resultado = previsoes_service.listar_previsoes()

    assert resultado["total_produtos"] == 2

    assert (
        resultado["resultados"][0]["previsao_disponivel"]
        is False
    )

    assert (
        resultado["resultados"][0]["erro"]["codigo"]
        == "ERRO_PREVISAO"
    )

    assert (
        resultado["resultados"][1]["previsao"]["total_estimado"]
        == 2.0
    )


def test_listar_previsoes_propaga_falha_de_dataset(
    banco_previsoes,
    monkeypatch,
):
    criar_produto(banco_previsoes)

    monkeypatch.setattr(
        previsoes_service,
        "_carregar_modelo",
        lambda: ModeloFake(),
    )

    def falhar_dataset():
        raise previsoes_service.DatasetNotAvailableError(
            "Dataset indisponível"
        )

    monkeypatch.setattr(
        previsoes_service,
        "_carregar_dataset",
        falhar_dataset,
    )

    with pytest.raises(
        previsoes_service.DatasetNotAvailableError
    ):
        previsoes_service.listar_previsoes()


def test_obter_previsao_produto_inexistente_nao_carrega_modelo(
    banco_previsoes,
    monkeypatch,
):
    def modelo_nao_deve_ser_carregado():
        pytest.fail("O modelo não deveria ser carregado.")

    monkeypatch.setattr(
        previsoes_service,
        "_carregar_modelo",
        modelo_nao_deve_ser_carregado,
    )

    with pytest.raises(
        previsoes_service.ProdutoNaoEncontradoError
    ):
        previsoes_service.obter_previsao(produto_id=999)


def test_obter_previsao_produto_inativo_e_tratado_como_inexistente(
    banco_previsoes,
):
    produto_id = criar_produto(
        banco_previsoes,
        ativo=0,
    )

    with pytest.raises(
        previsoes_service.ProdutoNaoEncontradoError
    ):
        previsoes_service.obter_previsao(
            produto_id=produto_id
        )


def test_obter_previsao_produto_existente(
    banco_previsoes,
    monkeypatch,
):
    produto_id = criar_produto(banco_previsoes)

    monkeypatch.setattr(
        previsoes_service,
        "_carregar_modelo",
        lambda: ModeloFake(),
    )

    monkeypatch.setattr(
        previsoes_service,
        "_carregar_dataset",
        lambda: dataset_valido(),
    )

    resultado = previsoes_service.obter_previsao(
        produto_id=produto_id,
        dias=14,
    )

    assert resultado["produto"]["id"] == produto_id
    assert resultado["previsao"]["horizonte_dias"] == 14
    assert resultado["reposicao"]["status"] == "OK"
