
import sqlite3

import pytest

from app.db.connection import connect
from app.db.init_db import initialize
from app.stock.service import (
    ChaveIdempotenciaInvalidaError,
    MovimentacaoJaCorrigidaError,
    MovimentacaoNaoElegivelError,
    SaldoEsperadoDivergenteError,
    SaldoInsuficienteError,
    corrigir_movimentacao,
    movimentar_estoque,
    previa_correcao_movimentacao,
)


@pytest.fixture
def correcao_teste(tmp_path):
    """Prepara banco real, produto, estoque, usuário e entrada manual."""

    db_path = tmp_path / "stock_correction_test.db"
    initialize(db_path)

    con = connect(db_path)

    try:
        produto_cursor = con.execute(
            """
            INSERT INTO produtos (sku, nome, categoria)
            VALUES (?, ?, ?)
            """,
            ("PROD-COR-001", "Produto para correção", "Geral"),
        )
        produto_id = produto_cursor.lastrowid

        con.execute(
            """
            INSERT INTO estoque (
                produto_id,
                quantidade_atual,
                estoque_minimo
            )
            VALUES (?, ?, ?)
            """,
            (produto_id, 10, 2),
        )

        usuario_cursor = con.execute(
            """
            INSERT INTO usuarios (
                nome,
                email,
                senha_hash,
                papel
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                "Administrador de teste",
                "admin.correcoes@example.com",
                "hash-de-teste",
                "ADMIN",
            ),
        )
        usuario_id = usuario_cursor.lastrowid

        con.commit()

    finally:
        con.close()

    # Cria a movimentação original usando o serviço real.
    movimentacao = movimentar_estoque(
        db_path=db_path,
        produto_id=produto_id,
        tipo="ENTRADA",
        quantidade=10,
        motivo="Entrada manual original",
        origem="manual",
    )

    return {
        "db_path": db_path,
        "produto_id": produto_id,
        "usuario_id": usuario_id,
        "movimentacao_id": movimentacao["id"],
    }


def consultar_banco(db_path, consulta, parametros=()):
    con = connect(db_path)

    try:
        return con.execute(consulta, parametros).fetchall()
    finally:
        con.close()


def consultar_saldo(db_path, produto_id):
    resultado = consultar_banco(
        db_path,
        """
        SELECT quantidade_atual
        FROM estoque
        WHERE produto_id = ?
        """,
        (produto_id,),
    )

    return resultado[0]["quantidade_atual"]


def contar_registros(db_path, tabela):
    # Os nomes das tabelas são constantes definidos nos testes.
    resultado = consultar_banco(
        db_path,
        f"SELECT COUNT(*) AS total FROM {tabela}",
    )

    return resultado[0]["total"]


def obter_movimentacao(db_path, movimentacao_id):
    resultado = consultar_banco(
        db_path,
        """
        SELECT *
        FROM movimentacoes_estoque
        WHERE id = ?
        """,
        (movimentacao_id,),
    )

    return dict(resultado[0]) if resultado else None


def obter_correcao(db_path, movimentacao_id):
    resultado = consultar_banco(
        db_path,
        """
        SELECT *
        FROM correcoes_movimentacao
        WHERE movimentacao_original_id = ?
        """,
        (movimentacao_id,),
    )

    return dict(resultado[0]) if resultado else None


def argumentos_correcao(correcao_teste, **alteracoes):
    argumentos = {
        "movimentacao_id": correcao_teste["movimentacao_id"],
        "quantidade_correta": 6,
        "justificativa": "Correção de entrada registrada incorretamente",
        "saldo_esperado": 20,
        "usuario_id": correcao_teste["usuario_id"],
        "chave_idempotencia": "correcao-teste-001",
        "db_path": correcao_teste["db_path"],
    }

    argumentos.update(alteracoes)

    return argumentos


def test_correcao_registra_ajuste_e_auditoria(correcao_teste):
    dados = correcao_teste
    db_path = dados["db_path"]

    original_antes = obter_movimentacao(
        db_path,
        dados["movimentacao_id"],
    )

    resposta, repeticao = corrigir_movimentacao(
        **argumentos_correcao(dados)
    )

    original_depois = obter_movimentacao(
        db_path,
        dados["movimentacao_id"],
    )

    compensatoria = obter_movimentacao(
        db_path,
        resposta["movimentacao_compensatoria_id"],
    )

    auditoria = obter_correcao(
        db_path,
        dados["movimentacao_id"],
    )

    assert repeticao is False

    assert resposta["movimentacao_original_id"] == dados["movimentacao_id"]
    assert resposta["quantidade_original"] == 10
    assert resposta["quantidade_correta"] == 6
    assert resposta["diferenca"] == -4

    # A movimentação original não pode ser alterada.
    assert original_depois == original_antes

    # A compensação precisa existir no histórico real.
    assert compensatoria is not None
    assert compensatoria["tipo"] == "AJUSTE"
    assert compensatoria["origem"] == "correcao_rf13"
    assert compensatoria["quantidade_anterior"] == 20
    assert compensatoria["quantidade_nova"] == 16

    # O registro de auditoria precisa estar persistido.
    assert auditoria is not None
    assert auditoria["usuario_id"] == dados["usuario_id"]
    assert auditoria["quantidade_original"] == 10
    assert auditoria["quantidade_correta"] == 6
    assert auditoria["diferenca"] == -4

    assert consultar_saldo(db_path, dados["produto_id"]) == 16
    assert contar_registros(db_path, "movimentacoes_estoque") == 2
    assert contar_registros(db_path, "correcoes_movimentacao") == 1


def test_repeticao_idempotente_nao_duplica_registros(correcao_teste):
    dados = correcao_teste
    argumentos = argumentos_correcao(dados)

    primeira_resposta, primeira_repeticao = corrigir_movimentacao(
        **argumentos
    )

    segunda_resposta, segunda_repeticao = corrigir_movimentacao(
        **argumentos
    )

    assert primeira_repeticao is False
    assert segunda_repeticao is True

    assert segunda_resposta == primeira_resposta

    assert consultar_saldo(
        dados["db_path"],
        dados["produto_id"],
    ) == 16

    assert contar_registros(
        dados["db_path"],
        "movimentacoes_estoque",
    ) == 2

    assert contar_registros(
        dados["db_path"],
        "correcoes_movimentacao",
    ) == 1


def test_chave_idempotencia_nao_pode_reutilizar_outros_dados(
    correcao_teste,
):
    dados = correcao_teste

    corrigir_movimentacao(**argumentos_correcao(dados))

    with pytest.raises(ChaveIdempotenciaInvalidaError):
        corrigir_movimentacao(
            **argumentos_correcao(
                dados,
                quantidade_correta=7,
            )
        )

    assert consultar_saldo(
        dados["db_path"],
        dados["produto_id"],
    ) == 16

    assert contar_registros(
        dados["db_path"],
        "correcoes_movimentacao",
    ) == 1


def test_chave_idempotencia_nao_pode_ser_reutilizada_por_outro_usuario(
    correcao_teste,
):
    dados = correcao_teste
    db_path = dados["db_path"]

    corrigir_movimentacao(**argumentos_correcao(dados))

    con = connect(db_path)

    try:
        cursor = con.execute(
            """
            INSERT INTO usuarios (
                nome,
                email,
                senha_hash,
                papel
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                "Segundo administrador",
                "admin.segundo@example.com",
                "hash-de-teste",
                "ADMIN",
            ),
        )

        segundo_usuario_id = cursor.lastrowid
        con.commit()

    finally:
        con.close()

    with pytest.raises(ChaveIdempotenciaInvalidaError):
        corrigir_movimentacao(
            **argumentos_correcao(
                dados,
                usuario_id=segundo_usuario_id,
            )
        )

    assert contar_registros(
        db_path,
        "correcoes_movimentacao",
    ) == 1


def test_movimentacao_nao_pode_ser_corrigida_duas_vezes(
    correcao_teste,
):
    dados = correcao_teste

    corrigir_movimentacao(**argumentos_correcao(dados))

    with pytest.raises(MovimentacaoJaCorrigidaError):
        corrigir_movimentacao(
            **argumentos_correcao(
                dados,
                quantidade_correta=5,
                chave_idempotencia="correcao-teste-002",
            )
        )

    assert consultar_saldo(
        dados["db_path"],
        dados["produto_id"],
    ) == 16

    assert contar_registros(
        dados["db_path"],
        "correcoes_movimentacao",
    ) == 1


def test_correcao_rejeita_saldo_esperado_divergente(correcao_teste):
    dados = correcao_teste

    with pytest.raises(SaldoEsperadoDivergenteError):
        corrigir_movimentacao(
            **argumentos_correcao(
                dados,
                saldo_esperado=19,
            )
        )

    assert consultar_saldo(
        dados["db_path"],
        dados["produto_id"],
    ) == 20

    assert contar_registros(
        dados["db_path"],
        "movimentacoes_estoque",
    ) == 1

    assert contar_registros(
        dados["db_path"],
        "correcoes_movimentacao",
    ) == 0


def test_correcao_nao_permite_saldo_negativo(correcao_teste):
    dados = correcao_teste
    db_path = dados["db_path"]

    movimentar_estoque(
        db_path=db_path,
        produto_id=dados["produto_id"],
        tipo="SAIDA",
        quantidade=18,
        motivo="Saída posterior à entrada original",
    )

    with pytest.raises(SaldoInsuficienteError):
        corrigir_movimentacao(
            **argumentos_correcao(
                dados,
                quantidade_correta=0,
                saldo_esperado=2,
            )
        )

    assert consultar_saldo(db_path, dados["produto_id"]) == 2

    assert contar_registros(
        db_path,
        "correcoes_movimentacao",
    ) == 0


def test_movimentacao_original_inexistente_nao_pode_ser_corrigida(
    correcao_teste,
):
    dados = correcao_teste

    with pytest.raises(MovimentacaoNaoElegivelError):
        corrigir_movimentacao(
            **argumentos_correcao(
                dados,
                movimentacao_id=999999,
            )
        )

    assert contar_registros(
        dados["db_path"],
        "correcoes_movimentacao",
    ) == 0


def test_previa_calcula_correcao_sem_alterar_banco(correcao_teste):
    dados = correcao_teste
    db_path = dados["db_path"]

    previa = previa_correcao_movimentacao(
        movimentacao_id=dados["movimentacao_id"],
        quantidade_correta=6,
        db_path=db_path,
    )

    assert previa["quantidade_original"] == 10
    assert previa["quantidade_correta"] == 6
    assert previa["diferenca"] == -4
    assert previa["saldo_atual"] == 20
    assert previa["saldo_projetado"] == 16
    assert previa["permitida"] is True

    assert consultar_saldo(db_path, dados["produto_id"]) == 20
    assert contar_registros(db_path, "movimentacoes_estoque") == 1
    assert contar_registros(db_path, "correcoes_movimentacao") == 0


def test_previa_indica_movimentacao_ja_corrigida(correcao_teste):
    dados = correcao_teste
    db_path = dados["db_path"]

    corrigir_movimentacao(**argumentos_correcao(dados))

    previa = previa_correcao_movimentacao(
        movimentacao_id=dados["movimentacao_id"],
        quantidade_correta=5,
        db_path=db_path,
    )

    assert previa["permitida"] is False


def test_previa_rejeita_quantidade_igual_a_original(correcao_teste):
    dados = correcao_teste

    with pytest.raises(ValueError):
        previa_correcao_movimentacao(
            movimentacao_id=dados["movimentacao_id"],
            quantidade_correta=10,
            db_path=dados["db_path"],
        )


def test_previa_rejeita_projecao_de_saldo_negativo(correcao_teste):
    dados = correcao_teste
    db_path = dados["db_path"]

    movimentar_estoque(
        db_path=db_path,
        produto_id=dados["produto_id"],
        tipo="SAIDA",
        quantidade=18,
        motivo="Saída posterior",
    )

    previa = previa_correcao_movimentacao(
        movimentacao_id=dados["movimentacao_id"],
        quantidade_correta=0,
        db_path=db_path,
    )

    assert previa["saldo_atual"] == 2
    assert previa["saldo_projetado"] == -8
    assert previa["permitida"] is False


@pytest.mark.parametrize(
    ("tipo", "origem"),
    [
        ("SAIDA", "manual"),
        ("AJUSTE", "manual"),
        ("ENTRADA", "sistema_vendas"),
    ],
)
def test_previa_rejeita_movimentacao_nao_elegivel(
    correcao_teste,
    tipo,
    origem,
):
    dados = correcao_teste
    db_path = dados["db_path"]

    movimentacao = movimentar_estoque(
        db_path=db_path,
        produto_id=dados["produto_id"],
        tipo=tipo,
        quantidade=1,
        motivo="Movimentação para testar elegibilidade",
        origem=origem,
    )

    with pytest.raises(MovimentacaoNaoElegivelError):
        previa_correcao_movimentacao(
            movimentacao_id=movimentacao["id"],
            quantidade_correta=2,
            db_path=db_path,
        )


def test_correcao_rejeita_movimentacao_nao_elegivel(correcao_teste):
    dados = correcao_teste
    db_path = dados["db_path"]

    movimentacao = movimentar_estoque(
        db_path=db_path,
        produto_id=dados["produto_id"],
        tipo="SAIDA",
        quantidade=1,
        motivo="Saída manual",
    )

    with pytest.raises(MovimentacaoNaoElegivelError):
        corrigir_movimentacao(
            **argumentos_correcao(
                dados,
                movimentacao_id=movimentacao["id"],
                chave_idempotencia="correcao-nao-elegivel",
            )
        )

    assert contar_registros(
        db_path,
        "correcoes_movimentacao",
    ) == 0


def test_falha_na_auditoria_reverte_correcao_completa(correcao_teste):
    dados = correcao_teste
    db_path = dados["db_path"]

    con = connect(db_path)

    try:
        con.execute(
            """
            CREATE TRIGGER falhar_auditoria_correcao_teste
            BEFORE INSERT ON correcoes_movimentacao
            BEGIN
                SELECT RAISE(ABORT, 'falha de auditoria');
            END;
            """
        )
        con.commit()

    finally:
        con.close()

    with pytest.raises(sqlite3.IntegrityError):
        corrigir_movimentacao(**argumentos_correcao(dados))

    # O saldo deve permanecer no valor anterior à tentativa.
    assert consultar_saldo(db_path, dados["produto_id"]) == 20

    # A movimentação original continua preservada.
    assert contar_registros(
        db_path,
        "movimentacoes_estoque",
    ) == 1

    # Nenhuma auditoria parcial pode permanecer.
    assert contar_registros(
        db_path,
        "correcoes_movimentacao",
    ) == 0
