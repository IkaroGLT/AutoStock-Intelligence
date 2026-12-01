
"""Testes de integração HTTP das rotas de produtos."""

import pytest
from fastapi.testclient import TestClient

from app.auth.repository import create_user
from app.auth.security import create_access_token
from app.db.init_db import initialize
from app.main import app


@pytest.fixture
def ambiente(tmp_path, monkeypatch):
    """Inicializa a aplicação completa com banco SQLite isolado."""

    db_path = tmp_path / "autostock_products_api.db"

    monkeypatch.setenv("AUTOSTOCK_DB_PATH", str(db_path))
    monkeypatch.setenv(
        "AUTOSTOCK_JWT_SECRET",
        "chave-temporaria-exclusiva-para-testes-com-mais-de-32-bytes",
    )

    initialize(db_path)

    admin = create_user(
        nome="Administrador Teste",
        email="admin.products@teste.local",
        password="SenhaAdmin123!",
        papel="ADMIN",
    )

    operador = create_user(
        nome="Operador Teste",
        email="operador.products@teste.local",
        password="SenhaOperador123!",
        papel="OPERADOR",
    )

    with TestClient(app) as client:
        yield {
            "client": client,
            "admin": admin,
            "operador": operador,
            "db_path": db_path,
        }


def headers(usuario):
    token = create_access_token(usuario["id"])
    return {"Authorization": f"Bearer {token}"}


def produto_payload(**overrides):
    dados = {
        "sku": "PROD-API-001",
        "ean": "7891234567890",
        "nome": "Produto de integração",
        "categoria": "Teste",
        "descricao": "Produto utilizado em testes HTTP reais.",
        "estoque_minimo": 5,
        "preco_custo_centavos": 1200,
        "preco_venda_centavos": 2000,
    }
    dados.update(overrides)
    return dados


def consultar_banco(ambiente, sql, parametros=()):
    import sqlite3

    with sqlite3.connect(ambiente["db_path"]) as con:
        con.row_factory = sqlite3.Row
        return con.execute(sql, parametros).fetchone()


def test_listar_produtos_exige_autenticacao(ambiente):
    response = ambiente["client"].get("/produtos")

    assert response.status_code == 401


@pytest.mark.parametrize("papel", ["admin", "operador"])
def test_usuarios_autorizados_podem_listar_produtos(ambiente, papel):
    usuario = ambiente[papel]

    response = ambiente["client"].get(
        "/produtos",
        headers=headers(usuario),
    )

    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_admin_cadastra_produto_e_cria_estoque_inicial(ambiente):
    response = ambiente["client"].post(
        "/produtos",
        json=produto_payload(),
        headers=headers(ambiente["admin"]),
    )

    assert response.status_code == 201

    produto = response.json()
    assert produto["sku"] == "PROD-API-001"
    assert produto["nome"] == "Produto de integração"

    registro = consultar_banco(
        ambiente,
        "SELECT id, sku FROM produtos WHERE sku = ?",
        ("PROD-API-001",),
    )

    assert registro is not None
    assert registro["id"] == produto["id"]

    estoque = consultar_banco(
    ambiente,
    """
    SELECT quantidade_atual, estoque_minimo
    FROM estoque
    WHERE produto_id = ?
    """,
    (produto["id"],),
    )

    assert estoque is not None
    assert estoque["quantidade_atual"] == 0
    assert estoque["estoque_minimo"] == 5


def test_operador_cadastra_produto_sem_informar_precos(ambiente):
    dados = produto_payload()
    dados.pop("preco_custo_centavos")
    dados.pop("preco_venda_centavos")

    response = ambiente["client"].post(
        "/produtos",
        json=dados,
        headers=headers(ambiente["operador"]),
    )

    assert response.status_code == 201
    assert "preco_custo_centavos" not in response.json()


def test_operador_nao_pode_informar_precos_no_cadastro(ambiente):
    response = ambiente["client"].post(
        "/produtos",
        json=produto_payload(),
        headers=headers(ambiente["operador"]),
    )

    assert response.status_code == 403


def test_operador_nao_recebe_preco_de_custo_na_consulta(ambiente):
    cadastro = ambiente["client"].post(
        "/produtos",
        json=produto_payload(),
        headers=headers(ambiente["admin"]),
    )

    assert cadastro.status_code == 201
    produto_id = cadastro.json()["id"]

    response = ambiente["client"].get(
        f"/produtos/{produto_id}",
        headers=headers(ambiente["operador"]),
    )

    assert response.status_code == 200
    assert "preco_custo_centavos" not in response.json()
    assert "preco_venda_centavos" in response.json()


def test_admin_recebe_dados_comerciais_na_consulta(ambiente):
    cadastro = ambiente["client"].post(
        "/produtos",
        json=produto_payload(),
        headers=headers(ambiente["admin"]),
    )

    produto_id = cadastro.json()["id"]

    response = ambiente["client"].get(
        f"/produtos/{produto_id}",
        headers=headers(ambiente["admin"]),
    )

    assert response.status_code == 200
    assert response.json()["preco_custo_centavos"] == 1200
    assert response.json()["preco_venda_centavos"] == 2000


def test_consultar_produto_inexistente_retorna_404(ambiente):
    response = ambiente["client"].get(
        "/produtos/999999",
        headers=headers(ambiente["admin"]),
    )

    assert response.status_code == 404


def test_cadastro_rejeita_sku_duplicado(ambiente):
    primeiro = ambiente["client"].post(
        "/produtos",
        json=produto_payload(),
        headers=headers(ambiente["admin"]),
    )

    assert primeiro.status_code == 201

    segundo = ambiente["client"].post(
        "/produtos",
        json=produto_payload(ean="7891234567891"),
        headers=headers(ambiente["admin"]),
    )

    assert segundo.status_code == 409


def test_cadastro_rejeita_ean_duplicado(ambiente):
    primeiro = ambiente["client"].post(
        "/produtos",
        json=produto_payload(),
        headers=headers(ambiente["admin"]),
    )

    assert primeiro.status_code == 201

    segundo = ambiente["client"].post(
        "/produtos",
        json=produto_payload(sku="PROD-API-002"),
        headers=headers(ambiente["admin"]),
    )

    assert segundo.status_code == 409


def test_cadastro_rejeita_campos_obrigatorios_vazios(ambiente):
    response = ambiente["client"].post(
        "/produtos",
        json=produto_payload(nome="   "),
        headers=headers(ambiente["admin"]),
    )

    assert response.status_code == 422


def test_cadastro_rejeita_campos_nao_declarados(ambiente):
    response = ambiente["client"].post(
        "/produtos",
        json=produto_payload(campo_inesperado="valor"),
        headers=headers(ambiente["admin"]),
    )

    assert response.status_code == 422


def test_admin_atualiza_produto(ambiente):
    cadastro = ambiente["client"].post(
        "/produtos",
        json=produto_payload(),
        headers=headers(ambiente["admin"]),
    )

    produto_id = cadastro.json()["id"]

    response = ambiente["client"].patch(
        f"/produtos/{produto_id}",
        json={
            "nome": "Produto atualizado",
            "estoque_minimo": 12,
            "preco_venda_centavos": 2500,
        },
        headers=headers(ambiente["admin"]),
    )

    assert response.status_code == 200
    assert response.json()["nome"] == "Produto atualizado"
    assert response.json()["estoque_minimo"] == 12
    assert response.json()["preco_venda_centavos"] == 2500


def test_operador_atualiza_campo_nao_comercial(ambiente):
    cadastro = ambiente["client"].post(
        "/produtos",
        json=produto_payload(),
        headers=headers(ambiente["admin"]),
    )

    produto_id = cadastro.json()["id"]

    response = ambiente["client"].patch(
        f"/produtos/{produto_id}",
        json={"nome": "Atualizado pelo operador"},
        headers=headers(ambiente["operador"]),
    )

    assert response.status_code == 200
    assert response.json()["nome"] == "Atualizado pelo operador"


def test_operador_nao_pode_alterar_precos(ambiente):
    cadastro = ambiente["client"].post(
        "/produtos",
        json=produto_payload(),
        headers=headers(ambiente["admin"]),
    )

    produto_id = cadastro.json()["id"]

    response = ambiente["client"].patch(
        f"/produtos/{produto_id}",
        json={"preco_venda_centavos": 3000},
        headers=headers(ambiente["operador"]),
    )

    assert response.status_code == 403


def test_atualizacao_vazia_e_rejeitada(ambiente):
    cadastro = ambiente["client"].post(
        "/produtos",
        json=produto_payload(),
        headers=headers(ambiente["admin"]),
    )

    produto_id = cadastro.json()["id"]

    response = ambiente["client"].patch(
        f"/produtos/{produto_id}",
        json={},
        headers=headers(ambiente["admin"]),
    )

    assert response.status_code == 422


def test_atualizacao_de_produto_inexistente_retorna_404(ambiente):
    response = ambiente["client"].patch(
        "/produtos/999999",
        json={"nome": "Produto inexistente"},
        headers=headers(ambiente["admin"]),
    )

    assert response.status_code == 404


def test_atualizacao_rejeita_preco_nulo(ambiente):
    cadastro = ambiente["client"].post(
        "/produtos",
        json=produto_payload(),
        headers=headers(ambiente["admin"]),
    )

    produto_id = cadastro.json()["id"]

    response = ambiente["client"].patch(
        f"/produtos/{produto_id}",
        json={"preco_venda_centavos": None},
        headers=headers(ambiente["admin"]),
    )

    assert response.status_code == 422


def test_cadastro_sem_token_e_rejeitado(ambiente):
    response = ambiente["client"].post(
        "/produtos",
        json=produto_payload(),
    )

    assert response.status_code == 401
