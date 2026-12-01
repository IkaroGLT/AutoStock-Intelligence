
"""Testes de integração HTTP das rotas de movimentação de estoque."""

import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.auth.repository import create_user
from app.auth.security import create_access_token
from app.db.init_db import initialize
from app.main import app


@pytest.fixture
def ambiente(tmp_path, monkeypatch):
    """Inicializa a aplicação completa com banco SQLite isolado."""

    db_path = tmp_path / "autostock_stock_api.db"

    monkeypatch.setenv("AUTOSTOCK_DB_PATH", str(db_path))
    monkeypatch.setenv(
        "AUTOSTOCK_JWT_SECRET",
        "chave-temporaria-exclusiva-para-testes-com-mais-de-32-bytes",
    )

    initialize(db_path)

    admin = create_user(
        nome="Administrador Estoque",
        email="admin.stock@teste.local",
        password="SenhaAdmin123!",
        papel="ADMIN",
    )

    operador = create_user(
        nome="Operador Estoque",
        email="operador.stock@teste.local",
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


def consultar_banco(ambiente, sql, parametros=()):
    with sqlite3.connect(ambiente["db_path"]) as con:
        con.row_factory = sqlite3.Row
        return con.execute(sql, parametros).fetchone()


def contar_registros(ambiente, tabela, condicao="", parametros=()):
    sql = f"SELECT COUNT(*) AS total FROM {tabela}"

    if condicao:
        sql += f" WHERE {condicao}"

    resultado = consultar_banco(ambiente, sql, parametros)
    return resultado["total"]


def cadastrar_produto(ambiente, sku="PROD-STOCK-001"):
    response = ambiente["client"].post(
        "/produtos",
        json={
            "sku": sku,
            "ean": None,
            "nome": "Produto para teste de estoque",
            "categoria": "Teste",
            "descricao": "Produto cadastrado pela API.",
            "estoque_minimo": 5,
            "preco_custo_centavos": 1000,
            "preco_venda_centavos": 2000,
        },
        headers=headers(ambiente["admin"]),
    )

    assert response.status_code == 201
    return response.json()["id"]


def movimentar(
    ambiente,
    produto_id,
    tipo="ENTRADA",
    quantidade=10,
    usuario=None,
    motivo="Movimentação de teste",
):
    usuario = usuario or ambiente["admin"]

    return ambiente["client"].post(
        "/movimentacoes",
        json={
            "produto_id": produto_id,
            "tipo": tipo,
            "quantidade": quantidade,
            "motivo": motivo,
        },
        headers=headers(usuario),
    )


def consultar_saldo(ambiente, produto_id):
    resultado = consultar_banco(
        ambiente,
        """
        SELECT quantidade_atual
        FROM estoque
        WHERE produto_id = ?
        """,
        (produto_id,),
    )

    assert resultado is not None
    return resultado["quantidade_atual"]


def preparar_entrada(ambiente, quantidade=10):
    produto_id = cadastrar_produto(ambiente)

    response = movimentar(
        ambiente,
        produto_id,
        tipo="ENTRADA",
        quantidade=quantidade,
    )

    assert response.status_code == 201
    return produto_id, response.json()


# ---------------------------------------------------------------------
# Autenticação e histórico
# ---------------------------------------------------------------------


def test_listar_movimentacoes_exige_autenticacao(ambiente):
    response = ambiente["client"].get("/movimentacoes")

    assert response.status_code == 401


@pytest.mark.parametrize("papel", ["admin", "operador"])
def test_usuarios_autorizados_podem_consultar_historico(ambiente, papel):
    usuario = ambiente[papel]

    response = ambiente["client"].get(
        "/movimentacoes",
        headers=headers(usuario),
    )

    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_historico_retorna_movimentacao_realizada(ambiente):
    produto_id, movimentacao = preparar_entrada(ambiente)

    response = ambiente["client"].get(
        "/movimentacoes",
        headers=headers(ambiente["admin"]),
    )

    assert response.status_code == 200

    movimentacoes = response.json()

    assert any(
        item.get("id") == movimentacao["id"]
        for item in movimentacoes
    )

    assert consultar_saldo(ambiente, produto_id) == 10


# ---------------------------------------------------------------------
# Entrada, saída e ajuste de estoque
# ---------------------------------------------------------------------


def test_operador_pode_registrar_entrada(ambiente):
    produto_id = cadastrar_produto(ambiente)

    response = movimentar(
        ambiente,
        produto_id,
        tipo="ENTRADA",
        quantidade=8,
        usuario=ambiente["operador"],
    )

    assert response.status_code == 201
    assert consultar_saldo(ambiente, produto_id) == 8


def test_operador_pode_registrar_saida_com_saldo_disponivel(ambiente):
    produto_id, _ = preparar_entrada(ambiente, quantidade=10)

    response = movimentar(
        ambiente,
        produto_id,
        tipo="SAIDA",
        quantidade=3,
        usuario=ambiente["operador"],
    )

    assert response.status_code == 201
    assert consultar_saldo(ambiente, produto_id) == 7


def test_saida_nao_pode_ultrapassar_saldo_disponivel(ambiente):
    produto_id = cadastrar_produto(ambiente)

    response = movimentar(
        ambiente,
        produto_id,
        tipo="SAIDA",
        quantidade=1,
    )

    assert response.status_code == 409
    assert consultar_saldo(ambiente, produto_id) == 0


def test_ajuste_de_estoque_exige_permissao_de_administrador(ambiente):
    produto_id, _ = preparar_entrada(ambiente)

    response = movimentar(
        ambiente,
        produto_id,
        tipo="AJUSTE",
        quantidade=5,
        usuario=ambiente["operador"],
    )

    assert response.status_code == 403
    assert consultar_saldo(ambiente, produto_id) == 10


def test_administrador_pode_registrar_ajuste(ambiente):
    produto_id, _ = preparar_entrada(ambiente)

    response = movimentar(
        ambiente,
        produto_id,
        tipo="AJUSTE",
        quantidade=5,
        usuario=ambiente["admin"],
    )

    assert response.status_code == 201
    assert consultar_saldo(ambiente, produto_id) == 5


# ---------------------------------------------------------------------
# Validação de dados
# ---------------------------------------------------------------------


@pytest.mark.parametrize(
    "tipo, quantidade",
    [
        ("ENTRADA", 0),
        ("SAIDA", 0),
        ("ENTRADA", -1),
        ("SAIDA", -1),
    ],
)
def test_movimentacao_rejeita_quantidade_invalida(
    ambiente,
    tipo,
    quantidade,
):
    produto_id = cadastrar_produto(ambiente)

    response = movimentar(
        ambiente,
        produto_id,
        tipo=tipo,
        quantidade=quantidade,
    )

    assert response.status_code == 422
    assert consultar_saldo(ambiente, produto_id) == 0


def test_movimentacao_rejeita_campos_nao_declarados(ambiente):
    produto_id = cadastrar_produto(ambiente)

    response = ambiente["client"].post(
        "/movimentacoes",
        json={
            "produto_id": produto_id,
            "tipo": "ENTRADA",
            "quantidade": 5,
            "motivo": "Teste",
            "campo_inesperado": "valor",
        },
        headers=headers(ambiente["admin"]),
    )

    assert response.status_code == 422
    assert consultar_saldo(ambiente, produto_id) == 0


def test_movimentacao_rejeita_motivo_vazio(ambiente):
    produto_id = cadastrar_produto(ambiente)

    response = movimentar(
        ambiente,
        produto_id,
        motivo="   ",
    )

    assert response.status_code == 422
    assert consultar_saldo(ambiente, produto_id) == 0


def test_movimentacao_rejeita_produto_inexistente(ambiente):
    response = movimentar(
        ambiente,
        produto_id=999999,
        tipo="ENTRADA",
        quantidade=5,
    )

    assert response.status_code == 404


# ---------------------------------------------------------------------
# Prévia de correção
# ---------------------------------------------------------------------


def test_previa_de_correcao_exige_autenticacao(ambiente):
    response = ambiente["client"].get(
        "/movimentacoes/1/correcao/previa",
        params={"quantidade_correta": 5},
    )

    assert response.status_code == 401


def test_operador_nao_pode_consultar_previa_de_correcao(ambiente):
    _, movimentacao = preparar_entrada(ambiente)

    response = ambiente["client"].get(
        f"/movimentacoes/{movimentacao['id']}/correcao/previa",
        params={"quantidade_correta": 5},
        headers=headers(ambiente["operador"]),
    )

    assert response.status_code == 403


def test_previa_de_correcao_nao_altera_estoque(ambiente):
    produto_id, movimentacao = preparar_entrada(ambiente, quantidade=10)

    saldo_antes = consultar_saldo(ambiente, produto_id)
    total_movimentacoes_antes = contar_registros(
        ambiente,
        "movimentacoes_estoque",
    )

    response = ambiente["client"].get(
        f"/movimentacoes/{movimentacao['id']}/correcao/previa",
        params={"quantidade_correta": 6},
        headers=headers(ambiente["admin"]),
    )

    assert response.status_code == 200
    assert consultar_saldo(ambiente, produto_id) == saldo_antes
    assert (
        contar_registros(ambiente, "movimentacoes_estoque")
        == total_movimentacoes_antes
    )


# ---------------------------------------------------------------------
# Correção de movimentações
# ---------------------------------------------------------------------


def payload_correcao(quantidade=6, saldo_esperado=10):
    return {
        "quantidade_correta": quantidade,
        "justificativa": "Correção de quantidade registrada incorretamente.",
        "saldo_esperado": saldo_esperado,
    }


def test_correcao_exige_autenticacao(ambiente):
    response = ambiente["client"].post(
        "/movimentacoes/1/correcao",
        json=payload_correcao(),
        headers={"Idempotency-Key": "correcao-teste-001"},
    )

    assert response.status_code == 401


def test_operador_nao_pode_corrigir_movimentacao(ambiente):
    _, movimentacao = preparar_entrada(ambiente)

    response = ambiente["client"].post(
        f"/movimentacoes/{movimentacao['id']}/correcao",
        json=payload_correcao(),
        headers={
            **headers(ambiente["operador"]),
            "Idempotency-Key": "correcao-operador-001",
        },
    )

    assert response.status_code == 403


def test_correcao_exige_chave_de_idempotencia(ambiente):
    _, movimentacao = preparar_entrada(ambiente)

    response = ambiente["client"].post(
        f"/movimentacoes/{movimentacao['id']}/correcao",
        json=payload_correcao(),
        headers=headers(ambiente["admin"]),
    )

    assert response.status_code == 422


def test_administrador_corrige_movimentacao_com_sucesso(ambiente):
    produto_id, movimentacao = preparar_entrada(ambiente, quantidade=10)

    response = ambiente["client"].post(
        f"/movimentacoes/{movimentacao['id']}/correcao",
        json=payload_correcao(quantidade=6, saldo_esperado=10),
        headers={
            **headers(ambiente["admin"]),
            "Idempotency-Key": "correcao-sucesso-001",
        },
    )

    assert response.status_code == 201

    # O saldo inicial era 10. A correção reduz a entrada para 6.
    assert consultar_saldo(ambiente, produto_id) == 6

    # A movimentação original permanece registrada.
    original = consultar_banco(
        ambiente,
        """
        SELECT quantidade_movimentada
        FROM movimentacoes_estoque
        WHERE id = ?
        """,
        (movimentacao["id"],),
    )

    assert original is not None
    assert original["quantidade_movimentada"] == 10

    # A correção gera uma movimentação compensatória e uma auditoria.
    assert contar_registros(
        ambiente,
        "correcoes_movimentacao",
    ) == 1

    assert contar_registros(
        ambiente,
        "movimentacoes_estoque",
    ) == 2


def test_repetir_correcao_com_mesma_chave_e_idempotente(ambiente):
    produto_id, movimentacao = preparar_entrada(ambiente, quantidade=10)

    url = f"/movimentacoes/{movimentacao['id']}/correcao"
    dados = payload_correcao(quantidade=6, saldo_esperado=10)
    cabecalhos = {
        **headers(ambiente["admin"]),
        "Idempotency-Key": "correcao-idempotente-001",
    }

    primeira = ambiente["client"].post(
        url,
        json=dados,
        headers=cabecalhos,
    )

    segunda = ambiente["client"].post(
        url,
        json=dados,
        headers=cabecalhos,
    )

    assert primeira.status_code == 201
    assert segunda.status_code == 200

    assert consultar_saldo(ambiente, produto_id) == 6
    assert contar_registros(ambiente, "correcoes_movimentacao") == 1
    assert contar_registros(ambiente, "movimentacoes_estoque") == 2


def test_correcao_rejeita_saldo_esperado_divergente(ambiente):
    produto_id, movimentacao = preparar_entrada(ambiente, quantidade=10)

    response = ambiente["client"].post(
        f"/movimentacoes/{movimentacao['id']}/correcao",
        json=payload_correcao(
            quantidade=6,
            saldo_esperado=999,
        ),
        headers={
            **headers(ambiente["admin"]),
            "Idempotency-Key": "correcao-saldo-divergente-001",
        },
    )

    assert response.status_code == 409
    assert consultar_saldo(ambiente, produto_id) == 10
    assert contar_registros(ambiente, "correcoes_movimentacao") == 0
