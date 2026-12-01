
"""Serviço central de movimentações e correções de estoque."""

import hashlib
import json
import sqlite3

from app.db.connection import connect


class MovimentacaoError(Exception):
    """Erro base das operações de movimentação."""


class ProdutoNaoEncontradoError(MovimentacaoError):
    """Produto inexistente."""


class EstoqueNaoEncontradoError(MovimentacaoError):
    """Produto sem registro correspondente na tabela estoque."""


class SaldoInsuficienteError(MovimentacaoError):
    """A saída ou correção ultrapassa o saldo disponível."""


class ReferenciaExternaDuplicadaError(MovimentacaoError):
    """Referência externa já utilizada pela mesma origem."""


class MovimentacaoConcorrenteError(MovimentacaoError):
    """O saldo foi alterado durante a operação."""


class ProdutoInativoError(MovimentacaoError):
    """Produto inativo não pode receber movimentações."""


class MovimentacaoNaoElegivelError(MovimentacaoError):
    """Movimentação não atende aos critérios para correção."""


class MovimentacaoJaCorrigidaError(MovimentacaoError):
    """Movimentação original já possui uma correção."""


class SaldoEsperadoDivergenteError(MovimentacaoError):
    """O saldo atual é diferente do saldo informado pelo cliente."""


class ChaveIdempotenciaInvalidaError(MovimentacaoError):
    """Chave de idempotência já utilizada com outros dados."""


def _validar_dados(
    produto_id,
    tipo,
    quantidade,
    motivo,
    origem,
    referencia_externa,
):
    if (
        not isinstance(produto_id, int)
        or isinstance(produto_id, bool)
        or produto_id <= 0
    ):
        raise ValueError("produto_id deve ser um inteiro positivo.")

    if not isinstance(tipo, str):
        raise ValueError("Tipo de movimentação inválido.")

    tipo = tipo.strip().upper()

    if tipo not in {"ENTRADA", "SAIDA", "AJUSTE"}:
        raise ValueError("Tipo deve ser ENTRADA, SAIDA ou AJUSTE.")

    if not isinstance(quantidade, int) or isinstance(quantidade, bool):
        raise ValueError("Quantidade deve ser um número inteiro.")

    if tipo in {"ENTRADA", "SAIDA"} and quantidade <= 0:
        raise ValueError(
            "Entrada e saída exigem quantidade inteira positiva."
        )

    if tipo == "AJUSTE" and quantidade < 0:
        raise ValueError("O saldo final do ajuste não pode ser negativo.")

    if not isinstance(motivo, str) or not motivo.strip():
        raise ValueError("O motivo da movimentação é obrigatório.")

    if not isinstance(origem, str) or not origem.strip():
        raise ValueError("A origem da movimentação é obrigatória.")

    if referencia_externa is not None:
        if (
            not isinstance(referencia_externa, str)
            or not referencia_externa.strip()
        ):
            raise ValueError("A referência externa não pode ser vazia.")

        referencia_externa = referencia_externa.strip()

    return (
        tipo,
        quantidade,
        motivo.strip(),
        origem.strip(),
        referencia_externa,
    )


def registrar_movimentacao_em_transacao(
    con,
    *,
    produto_id,
    tipo,
    quantidade,
    motivo,
    origem="manual",
    referencia_externa=None,
):
    """
    Registra uma movimentação dentro de uma transação existente.

    O chamador deve iniciar a transação com BEGIN IMMEDIATE
    e será responsável pelo commit ou rollback externo.

    Um SAVEPOINT protege a operação para permitir que o chamador
    trate uma falha sem perder outras operações da transação.
    """

    if not con.in_transaction:
        raise RuntimeError(
            "A conexão precisa possuir uma transação ativa."
        )

    (
        tipo,
        quantidade,
        motivo,
        origem,
        referencia_externa,
    ) = _validar_dados(
        produto_id,
        tipo,
        quantidade,
        motivo,
        origem,
        referencia_externa,
    )

    savepoint = "sp_movimentacao_estoque"
    con.execute(f"SAVEPOINT {savepoint}")

    try:
        produto = con.execute(
            """
            SELECT p.id, p.ativo, e.quantidade_atual
            FROM produtos p
            LEFT JOIN estoque e ON e.produto_id = p.id
            WHERE p.id = ?
            """,
            (produto_id,),
        ).fetchone()

        if produto is None:
            raise ProdutoNaoEncontradoError(
                "Produto não encontrado."
            )

        if not produto["ativo"]:
            raise ProdutoInativoError(
                "Não é permitido movimentar estoque de um produto inativo."
            )

        if produto["quantidade_atual"] is None:
            raise EstoqueNaoEncontradoError(
                "Produto não possui registro de estoque."
            )

        saldo_anterior = produto["quantidade_atual"]

        if referencia_externa is not None:
            existente = con.execute(
                """
                SELECT id
                FROM movimentacoes_estoque
                WHERE origem = ?
                  AND referencia_externa = ?
                """,
                (origem, referencia_externa),
            ).fetchone()

            if existente is not None:
                raise ReferenciaExternaDuplicadaError(
                    "Referência externa já utilizada."
                )

        if tipo == "ENTRADA":
            saldo_novo = saldo_anterior + quantidade

        elif tipo == "SAIDA":
            if quantidade > saldo_anterior:
                raise SaldoInsuficienteError(
                    "Saldo insuficiente para realizar a saída."
                )

            saldo_novo = saldo_anterior - quantidade

        else:
            # AJUSTE representa o saldo final desejado.
            saldo_novo = quantidade

        quantidade_movimentada = abs(
            saldo_novo - saldo_anterior
        )

        atualizado = con.execute(
            """
            UPDATE estoque
            SET quantidade_atual = ?,
                atualizado_em = strftime(
                    '%Y-%m-%dT%H:%M:%fZ', 'now'
                )
            WHERE produto_id = ?
              AND quantidade_atual = ?
            """,
            (saldo_novo, produto_id, saldo_anterior),
        )

        if atualizado.rowcount != 1:
            raise MovimentacaoConcorrenteError(
                "Não foi possível confirmar a atualização do saldo."
            )

        cursor = con.execute(
            """
            INSERT INTO movimentacoes_estoque (
                produto_id,
                tipo,
                quantidade_anterior,
                quantidade_nova,
                quantidade_movimentada,
                motivo,
                origem,
                referencia_externa
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                produto_id,
                tipo,
                saldo_anterior,
                saldo_novo,
                quantidade_movimentada,
                motivo,
                origem,
                referencia_externa,
            ),
        )

        movimentacao = con.execute(
            """
            SELECT
                id,
                produto_id,
                tipo,
                quantidade_anterior,
                quantidade_nova,
                quantidade_movimentada,
                motivo,
                origem,
                referencia_externa,
                criado_em
            FROM movimentacoes_estoque
            WHERE id = ?
            """,
            (cursor.lastrowid,),
        ).fetchone()

        con.execute(f"RELEASE SAVEPOINT {savepoint}")

        return dict(movimentacao)

    except Exception as erro:
        con.execute(f"ROLLBACK TO SAVEPOINT {savepoint}")
        con.execute(f"RELEASE SAVEPOINT {savepoint}")

        if (
            isinstance(erro, sqlite3.IntegrityError)
            and referencia_externa is not None
            and "UNIQUE constraint failed" in str(erro)
            and "movimentacoes_estoque.origem" in str(erro)
        ):
            raise ReferenciaExternaDuplicadaError(
                "Referência externa já utilizada."
            ) from erro

        raise


def movimentar_estoque(
    *,
    produto_id,
    tipo,
    quantidade,
    motivo,
    origem="manual",
    referencia_externa=None,
    db_path=None,
):
    """Executa uma movimentação completa com transação própria."""

    con = connect(path=db_path)

    try:
        con.execute("BEGIN IMMEDIATE")

        resultado = registrar_movimentacao_em_transacao(
            con,
            produto_id=produto_id,
            tipo=tipo,
            quantidade=quantidade,
            motivo=motivo,
            origem=origem,
            referencia_externa=referencia_externa,
        )

        con.commit()
        return resultado

    except Exception:
        con.rollback()
        raise

    finally:
        con.close()


def _validar_dados_correcao(
    movimentacao_id,
    quantidade_correta,
    justificativa,
    saldo_esperado,
    usuario_id,
    chave_idempotencia,
):
    """Valida os dados necessários para uma correção RF-13."""

    if (
        not isinstance(movimentacao_id, int)
        or isinstance(movimentacao_id, bool)
        or movimentacao_id <= 0
    ):
        raise ValueError(
            "movimentacao_id deve ser um inteiro positivo."
        )

    if (
        not isinstance(quantidade_correta, int)
        or isinstance(quantidade_correta, bool)
        or quantidade_correta < 0
    ):
        raise ValueError(
            "quantidade_correta deve ser um inteiro não negativo."
        )

    if (
        not isinstance(saldo_esperado, int)
        or isinstance(saldo_esperado, bool)
        or saldo_esperado < 0
    ):
        raise ValueError(
            "saldo_esperado deve ser um inteiro não negativo."
        )

    if (
        not isinstance(usuario_id, int)
        or isinstance(usuario_id, bool)
        or usuario_id <= 0
    ):
        raise ValueError("usuario_id deve ser um inteiro positivo.")

    if not isinstance(justificativa, str):
        raise ValueError("A justificativa deve ser um texto.")

    justificativa = justificativa.strip()

    if not justificativa:
        raise ValueError("A justificativa é obrigatória.")

    if len(justificativa) > 500:
        raise ValueError(
            "A justificativa deve possuir no máximo 500 caracteres."
        )

    if not isinstance(chave_idempotencia, str):
        raise ValueError("A chave de idempotência é obrigatória.")

    chave_idempotencia = chave_idempotencia.strip()

    if not chave_idempotencia:
        raise ValueError("A chave de idempotência é obrigatória.")

    if len(chave_idempotencia) > 128:
        raise ValueError(
            "A chave de idempotência deve possuir no máximo 128 caracteres."
        )

    return justificativa, chave_idempotencia


def _gerar_hash_correcao(
    *,
    movimentacao_id,
    quantidade_correta,
    justificativa,
    saldo_esperado,
):
    """
    Gera um hash estável dos dados da operação.

    A chave de idempotência não faz parte do hash:
    ela identifica a tentativa; o hash identifica seu conteúdo.
    """

    dados = {
        "movimentacao_id": movimentacao_id,
        "quantidade_correta": quantidade_correta,
        "justificativa": justificativa,
        "saldo_esperado": saldo_esperado,
    }

    representacao = json.dumps(
        dados,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )

    return hashlib.sha256(
        representacao.encode("utf-8")
    ).hexdigest()


def _obter_movimentacao_original(con, movimentacao_id):
    """Consulta a movimentação original e o saldo atual do produto."""

    return con.execute(
        """
        SELECT
            m.id,
            m.produto_id,
            m.tipo,
            m.quantidade_movimentada,
            m.origem,
            m.criado_em,
            e.quantidade_atual AS saldo_atual
        FROM movimentacoes_estoque m
        LEFT JOIN estoque e ON e.produto_id = m.produto_id
        WHERE m.id = ?
        """,
        (movimentacao_id,),
    ).fetchone()


def _validar_elegibilidade_correcao(movimentacao):
    """Confirma se a movimentação pode ser corrigida pela RF-13."""

    if movimentacao is None:
        raise MovimentacaoNaoElegivelError(
            "Movimentação original não encontrada."
        )

    if (
        movimentacao["tipo"] != "ENTRADA"
        or movimentacao["origem"] != "manual"
        or movimentacao["quantidade_movimentada"] <= 0
    ):
        raise MovimentacaoNaoElegivelError(
            "Somente entradas manuais podem ser corrigidas."
        )

    if movimentacao["saldo_atual"] is None:
        raise EstoqueNaoEncontradoError(
            "O produto não possui registro de estoque."
        )


def _montar_resposta_correcao(con, correcao_id):
    """Monta a resposta pública a partir dos registros persistidos."""

    resultado = con.execute(
        """
        SELECT
            c.id AS correcao_id,
            c.movimentacao_original_id,
            c.movimentacao_compensatoria_id,
            m.produto_id,
            c.quantidade_original,
            c.quantidade_correta,
            c.diferenca,
            m.quantidade_anterior AS saldo_anterior,
            m.quantidade_nova AS saldo_novo,
            c.justificativa,
            c.usuario_id,
            c.criado_em
        FROM correcoes_movimentacao c
        JOIN movimentacoes_estoque m
            ON m.id = c.movimentacao_compensatoria_id
        WHERE c.id = ?
        """,
        (correcao_id,),
    ).fetchone()

    if resultado is None:
        raise RuntimeError(
            "Não foi possível recuperar a correção registrada."
        )

    return dict(resultado)


def _obter_correcao_por_chave(con, chave_idempotencia):
    """Localiza uma correção previamente registrada pela chave."""

    return con.execute(
        """
        SELECT
            id,
            usuario_id,
            hash_requisicao
        FROM correcoes_movimentacao
        WHERE chave_idempotencia = ?
        """,
        (chave_idempotencia,),
    ).fetchone()


def previa_correcao_movimentacao(
    *,
    movimentacao_id,
    quantidade_correta,
    db_path=None,
):
    """
    Calcula uma prévia sem modificar o banco de dados.

    O saldo projetado considera a diferença entre a quantidade
    original e a quantidade correta, preservando movimentações
    posteriores à entrada original.
    """

    if (
        not isinstance(movimentacao_id, int)
        or isinstance(movimentacao_id, bool)
        or movimentacao_id <= 0
    ):
        raise ValueError(
            "movimentacao_id deve ser um inteiro positivo."
        )

    if (
        not isinstance(quantidade_correta, int)
        or isinstance(quantidade_correta, bool)
        or quantidade_correta < 0
    ):
        raise ValueError(
            "quantidade_correta deve ser um inteiro não negativo."
        )

    con = connect(path=db_path)

    try:
        movimentacao = _obter_movimentacao_original(
            con,
            movimentacao_id,
        )

        _validar_elegibilidade_correcao(movimentacao)

        ja_corrigida = con.execute(
            """
            SELECT id
            FROM correcoes_movimentacao
            WHERE movimentacao_original_id = ?
            """,
            (movimentacao_id,),
        ).fetchone()

        quantidade_original = movimentacao["quantidade_movimentada"]

        if quantidade_correta == quantidade_original:
            raise ValueError(
                "A quantidade correta deve ser diferente da original."
            )

        diferenca = quantidade_correta - quantidade_original
        saldo_atual = movimentacao["saldo_atual"]
        saldo_projetado = saldo_atual + diferenca

        permitida = (
            ja_corrigida is None
            and saldo_projetado >= 0
        )

        return {
            "movimentacao_original_id": movimentacao_id,
            "produto_id": movimentacao["produto_id"],
            "quantidade_original": quantidade_original,
            "quantidade_correta": quantidade_correta,
            "diferenca": diferenca,
            "saldo_atual": saldo_atual,
            "saldo_projetado": saldo_projetado,
            "permitida": permitida,
        }

    finally:
        con.close()


def corrigir_movimentacao(
    *,
    movimentacao_id,
    quantidade_correta,
    justificativa,
    saldo_esperado,
    usuario_id,
    chave_idempotencia,
    db_path=None,
):
    """
    Corrige uma entrada manual sem alterar a movimentação original.

    Retorna uma tupla:
        (dados_da_correcao, repeticao_idempotente)

    Quando repeticao_idempotente for True, a operação já havia sido
    realizada com a mesma chave, usuário e conteúdo.
    """

    justificativa, chave_idempotencia = _validar_dados_correcao(
        movimentacao_id,
        quantidade_correta,
        justificativa,
        saldo_esperado,
        usuario_id,
        chave_idempotencia,
    )

    hash_requisicao = _gerar_hash_correcao(
        movimentacao_id=movimentacao_id,
        quantidade_correta=quantidade_correta,
        justificativa=justificativa,
        saldo_esperado=saldo_esperado,
    )

    con = connect(path=db_path)

    try:
        # Serializa operações de escrita para evitar duas correções
        # concorrentes sobre a mesma movimentação.
        con.execute("BEGIN IMMEDIATE")

        # A idempotência é verificada antes do saldo esperado.
        # Assim, uma repetição legítima continua funcionando mesmo
        # que o saldo tenha mudado depois da primeira execução.
        correcao_existente = _obter_correcao_por_chave(
            con,
            chave_idempotencia,
        )

        if correcao_existente is not None:
            mesma_operacao = (
                correcao_existente["hash_requisicao"] == hash_requisicao
                and correcao_existente["usuario_id"] == usuario_id
            )

            if not mesma_operacao:
                raise ChaveIdempotenciaInvalidaError(
                    "A chave de idempotência já foi utilizada "
                    "com outros dados ou por outro usuário."
                )

            resposta = _montar_resposta_correcao(
                con,
                correcao_existente["id"],
            )

            con.commit()
            return resposta, True

        movimentacao = _obter_movimentacao_original(
            con,
            movimentacao_id,
        )

        _validar_elegibilidade_correcao(movimentacao)

        quantidade_original = movimentacao["quantidade_movimentada"]

        if quantidade_correta == quantidade_original:
            raise ValueError(
                "A quantidade correta deve ser diferente da original."
            )

        ja_corrigida = con.execute(
            """
            SELECT id
            FROM correcoes_movimentacao
            WHERE movimentacao_original_id = ?
            """,
            (movimentacao_id,),
        ).fetchone()

        if ja_corrigida is not None:
            raise MovimentacaoJaCorrigidaError(
                "Esta movimentação já possui uma correção registrada."
            )

        saldo_atual = movimentacao["saldo_atual"]

        if saldo_atual != saldo_esperado:
            raise SaldoEsperadoDivergenteError(
                "O saldo atual foi alterado. Consulte uma nova prévia "
                "antes de confirmar a correção."
            )

        diferenca = quantidade_correta - quantidade_original
        saldo_novo = saldo_atual + diferenca

        if saldo_novo < 0:
            raise SaldoInsuficienteError(
                "A correção produziria um saldo negativo."
            )

        # AJUSTE recebe o saldo final calculado, e não a diferença.
        # A função central registra o movimento e atualiza o estoque.
        movimentacao_compensatoria = registrar_movimentacao_em_transacao(
            con,
            produto_id=movimentacao["produto_id"],
            tipo="AJUSTE",
            quantidade=saldo_novo,
            motivo=(
                f"Correção RF-13 da movimentação #{movimentacao_id}: "
                f"{justificativa}"
            ),
            origem="correcao_rf13",
            referencia_externa=None,
        )

        cursor = con.execute(
            """
            INSERT INTO correcoes_movimentacao (
                movimentacao_original_id,
                movimentacao_compensatoria_id,
                usuario_id,
                quantidade_original,
                quantidade_correta,
                diferenca,
                justificativa,
                chave_idempotencia,
                hash_requisicao
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                movimentacao_id,
                movimentacao_compensatoria["id"],
                usuario_id,
                quantidade_original,
                quantidade_correta,
                diferenca,
                justificativa,
                chave_idempotencia,
                hash_requisicao,
            ),
        )

        resposta = _montar_resposta_correcao(
            con,
            cursor.lastrowid,
        )

        con.commit()

        return resposta, False

    except Exception:
        con.rollback()
        raise

    finally:
        con.close()
