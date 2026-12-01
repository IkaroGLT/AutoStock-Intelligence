
"""Consultas de histórico de movimentações de estoque."""

from app.db.connection import connect


def listar_movimentacoes(*, db_path=None):
    """
    Lista movimentações com os dados do produto e vínculos de correção.

    A consulta não altera o banco de dados.
    """

    con = connect(path=db_path)

    try:
        registros = con.execute(
            """
            SELECT
                m.id,
                m.produto_id,
                p.nome AS produto_nome,
                m.tipo,
                m.quantidade_anterior,
                m.quantidade_nova,
                m.quantidade_movimentada,
                m.motivo,
                m.origem,
                m.referencia_externa,
                m.criado_em,

                CASE
                    WHEN correcao_original.id IS NOT NULL THEN 1
                    ELSE 0
                END AS corrigida,

                correcao_compensatoria.movimentacao_original_id
                    AS correction_of

            FROM movimentacoes_estoque AS m

            INNER JOIN produtos AS p
                ON p.id = m.produto_id

            LEFT JOIN correcoes_movimentacao AS correcao_original
                ON correcao_original.movimentacao_original_id = m.id

            LEFT JOIN correcoes_movimentacao AS correcao_compensatoria
                ON correcao_compensatoria.movimentacao_compensatoria_id = m.id

            ORDER BY
                m.criado_em DESC,
                m.id DESC
            """
        ).fetchall()

        return [dict(registro) for registro in registros]

    finally:
        con.close()
