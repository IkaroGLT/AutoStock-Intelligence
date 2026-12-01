import pytest
import sqlite3

from app.db.connection import connect
from app.db.init_db import initialize
from app.products import service as products_service


@pytest.fixture
def banco_produtos(tmp_path, monkeypatch):
    """Prepara um banco SQLite isolado para cada teste."""

    db_path = tmp_path / "products_test.db"
    initialize(db_path)

    # Faz o serviço utilizar exclusivamente o banco temporário.
    monkeypatch.setattr(
        products_service,
        "connect",
        lambda: connect(db_path),
    )

    return db_path


def criar_produto_teste(
    *,
    sku="PROD-001",
    ean=None,
    nome="Produto de teste",
    categoria="Geral",
    descricao="Descrição de teste",
    estoque_minimo=2,
    preco_custo_centavos=1000,
    preco_venda_centavos=1500,
):
    """Cria um produto usando o serviço real da aplicação."""

    return products_service.criar_produto(
        sku=sku,
        ean=ean,
        nome=nome,
        categoria=categoria,
        descricao=descricao,
        estoque_minimo=estoque_minimo,
        preco_custo_centavos=preco_custo_centavos,
        preco_venda_centavos=preco_venda_centavos,
    )


def consultar_quantidade(db_path, produto_id):
    con = connect(db_path)

    try:
        registro = con.execute(
            """
            SELECT quantidade_atual
            FROM estoque
            WHERE produto_id = ?
            """,
            (produto_id,),
        ).fetchone()

        return registro["quantidade_atual"]

    finally:
        con.close()


def definir_quantidade(db_path, produto_id, quantidade):
    con = connect(db_path)

    try:
        con.execute(
            """
            UPDATE estoque
            SET quantidade_atual = ?
            WHERE produto_id = ?
            """,
            (quantidade, produto_id),
        )
        con.commit()

    finally:
        con.close()


def consultar_total_produtos(db_path):
    con = connect(db_path)

    try:
        return con.execute(
            "SELECT COUNT(*) FROM produtos"
        ).fetchone()[0]

    finally:
        con.close()


def test_listar_produtos_retorna_produtos_cadastrados(
    banco_produtos,
):
    criar_produto_teste(sku="PROD-001", nome="Produto A")
    criar_produto_teste(sku="PROD-002", nome="Produto B")

    produtos = products_service.listar_produtos()

    assert len(produtos) == 2
    assert {produto["nome"] for produto in produtos} == {
        "Produto A",
        "Produto B",
    }


def test_listar_produtos_sem_cadastros_retorna_lista_vazia(
    banco_produtos,
):
    produtos = products_service.listar_produtos()

    assert produtos == []


def test_obter_produto_retorna_dados_cadastrais_e_estoque(
    banco_produtos,
):
    criado = criar_produto_teste(
        sku="PROD-001",
        ean="7891234567890",
    )

    produto = products_service.obter_produto(criado["id"])

    assert produto["id"] == criado["id"]
    assert produto["sku"] == "PROD-001"
    assert produto["ean"] == "7891234567890"
    assert produto["nome"] == "Produto de teste"
    assert produto["ativo"] is True
    assert produto["quantidade_atual"] == 0
    assert produto["estoque_minimo"] == 2


def test_obter_produto_inexistente_lanca_erro(
    banco_produtos,
):
    with pytest.raises(
        products_service.ProdutoNaoEncontradoError
    ):
        products_service.obter_produto(999)


def test_criar_produto_cria_cadastro_e_estoque(
    banco_produtos,
):
    produto = criar_produto_teste(
        sku="PROD-001",
        ean="7891234567890",
        estoque_minimo=5,
    )

    assert produto["id"] is not None
    assert produto["sku"] == "PROD-001"
    assert produto["ean"] == "7891234567890"
    assert produto["quantidade_atual"] == 0
    assert produto["estoque_minimo"] == 5
    assert produto["ativo"] is True


def test_criar_produto_com_sku_duplicado_lanca_erro(
    banco_produtos,
):
    criar_produto_teste(sku="PROD-001")

    with pytest.raises(products_service.ProdutoDuplicadoError):
        criar_produto_teste(
            sku="PROD-001",
            nome="Outro produto",
        )

    assert consultar_total_produtos(banco_produtos) == 1


def test_criar_produto_com_ean_duplicado_lanca_erro(
    banco_produtos,
):
    criar_produto_teste(
        sku="PROD-001",
        ean="7891234567890",
    )

    with pytest.raises(products_service.ProdutoDuplicadoError):
        criar_produto_teste(
            sku="PROD-002",
            ean="7891234567890",
        )

    assert consultar_total_produtos(banco_produtos) == 1


def test_falha_ao_criar_estoque_reverte_cadastro_do_produto(
    banco_produtos,
):
    con = connect(banco_produtos)

    try:
        con.execute(
            """
            CREATE TRIGGER falhar_criacao_estoque
            BEFORE INSERT ON estoque
            BEGIN
                SELECT RAISE(ABORT, 'falha simulada');
            END;
            """
        )
        con.commit()

    finally:
        con.close()

    with pytest.raises(sqlite3.IntegrityError, match="falha simulada"):
        criar_produto_teste(sku="PROD-001")

    assert consultar_total_produtos(banco_produtos) == 0


def test_atualizar_produto_altera_campos_informados(
    banco_produtos,
):
    criado = criar_produto_teste(sku="PROD-001")

    atualizado = products_service.atualizar_produto(
        criado["id"],
        {
            "nome": "Produto atualizado",
            "categoria": "Eletrônicos",
            "descricao": "Nova descrição",
            "preco_custo_centavos": 2000,
            "preco_venda_centavos": 3500,
        },
    )

    assert atualizado["nome"] == "Produto atualizado"
    assert atualizado["categoria"] == "Eletrônicos"
    assert atualizado["descricao"] == "Nova descrição"
    assert atualizado["preco_custo_centavos"] == 2000
    assert atualizado["preco_venda_centavos"] == 3500


def test_atualizar_produto_inexistente_lanca_erro(
    banco_produtos,
):
    with pytest.raises(
        products_service.ProdutoNaoEncontradoError
    ):
        products_service.atualizar_produto(
            999,
            {"nome": "Produto inexistente"},
        )


@pytest.mark.parametrize(
    ("campo", "valor"),
    [
        ("sku", "PROD-001"),
        ("ean", "7891234567890"),
    ],
)
def test_atualizar_produto_com_identificador_duplicado_lanca_erro(
    banco_produtos,
    campo,
    valor,
):
    criar_produto_teste(
        sku="PROD-001",
        ean="7891234567890",
    )

    segundo = criar_produto_teste(
        sku="PROD-002",
        ean="7891234567891",
    )

    with pytest.raises(products_service.ProdutoDuplicadoError):
        products_service.atualizar_produto(
            segundo["id"],
            {campo: valor},
        )

    produto = products_service.obter_produto(segundo["id"])

    assert produto["sku"] == "PROD-002"
    assert produto["ean"] == "7891234567891"


def test_atualizar_estoque_minimo_preserva_quantidade_atual(
    banco_produtos,
):
    criado = criar_produto_teste(
        sku="PROD-001",
        estoque_minimo=2,
    )

    definir_quantidade(banco_produtos, criado["id"], 15)

    atualizado = products_service.atualizar_produto(
        criado["id"],
        {"estoque_minimo": 8},
    )

    assert atualizado["estoque_minimo"] == 8
    assert atualizado["quantidade_atual"] == 15
    assert consultar_quantidade(
        banco_produtos,
        criado["id"],
    ) == 15


def test_atualizar_dados_comerciais_preserva_quantidade_atual(
    banco_produtos,
):
    criado = criar_produto_teste(sku="PROD-001")

    definir_quantidade(banco_produtos, criado["id"], 20)

    atualizado = products_service.atualizar_produto(
        criado["id"],
        {
            "preco_custo_centavos": 2500,
            "preco_venda_centavos": 4000,
        },
    )

    assert atualizado["preco_custo_centavos"] == 2500
    assert atualizado["preco_venda_centavos"] == 4000
    assert atualizado["quantidade_atual"] == 20
    assert consultar_quantidade(
        banco_produtos,
        criado["id"],
    ) == 20