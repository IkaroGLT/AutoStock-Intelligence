
"""Serviço de cadastro, consulta e atualização de produtos."""

import sqlite3

from app.db.connection import connect


class ProdutoNaoEncontradoError(Exception):
    """Produto não encontrado."""


class ProdutoDuplicadoError(Exception):
    """SKU ou EAN já cadastrado."""


def _produto_para_dict(registro):
    produto = dict(registro)
    produto["ativo"] = bool(produto["ativo"])
    return produto


def _buscar_produto(con, produto_id):
    return con.execute(
        """
        SELECT
            p.id,
            p.sku,
            p.ean,
            p.nome,
            p.categoria,
            p.descricao,
            p.preco_custo_centavos,
            p.preco_venda_centavos,
            p.ativo,
            p.criado_em,
            p.atualizado_em,
            e.quantidade_atual,
            e.estoque_minimo,
            e.atualizado_em AS estoque_atualizado_em
        FROM produtos p
        INNER JOIN estoque e ON e.produto_id = p.id
        WHERE p.id = ?
        """,
        (produto_id,),
    ).fetchone()


def listar_produtos():
    """Lista produtos com seus respectivos dados de estoque."""

    con = connect()

    try:
        registros = con.execute(
            """
            SELECT
                p.id,
                p.sku,
                p.ean,
                p.nome,
                p.categoria,
                p.descricao,
                p.preco_custo_centavos,
                p.preco_venda_centavos,
                p.ativo,
                p.criado_em,
                p.atualizado_em,
                e.quantidade_atual,
                e.estoque_minimo,
                e.atualizado_em AS estoque_atualizado_em
            FROM produtos p
            INNER JOIN estoque e ON e.produto_id = p.id
            ORDER BY p.nome COLLATE NOCASE, p.id
            """
        ).fetchall()

        return [_produto_para_dict(item) for item in registros]

    finally:
        con.close()


def obter_produto(produto_id: int):
    """Busca um produto pelo identificador."""

    con = connect()

    try:
        registro = _buscar_produto(con, produto_id)

        if registro is None:
            raise ProdutoNaoEncontradoError(
                "Produto não encontrado."
            )

        return _produto_para_dict(registro)

    finally:
        con.close()


def criar_produto(
    *,
    sku: str,
    ean: str | None,
    nome: str,
    categoria: str,
    descricao: str | None,
    estoque_minimo: int,
    preco_custo_centavos: int,
    preco_venda_centavos: int,
):
    """
    Cadastra o produto e seu registro de estoque
    na mesma transação.

    Todo produto começa com quantidade atual igual a zero.
    """

    con = connect()

    try:
        con.execute("BEGIN IMMEDIATE")

        cursor = con.execute(
            """
            INSERT INTO produtos (
                sku,
                ean,
                nome,
                categoria,
                descricao,
                preco_custo_centavos,
                preco_venda_centavos
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                sku,
                ean,
                nome,
                categoria,
                descricao,
                preco_custo_centavos,
                preco_venda_centavos,
            ),
        )

        produto_id = cursor.lastrowid

        con.execute(
            """
            INSERT INTO estoque (
                produto_id,
                quantidade_atual,
                estoque_minimo
            )
            VALUES (?, 0, ?)
            """,
            (produto_id, estoque_minimo),
        )

        produto = _buscar_produto(con, produto_id)

        con.commit()

        return _produto_para_dict(produto)

    except sqlite3.IntegrityError as erro:
        con.rollback()

        mensagem = str(erro)

        if (
            "produtos.sku" in mensagem
            or "produtos.ean" in mensagem
        ):
            raise ProdutoDuplicadoError(
                "Já existe um produto com esse SKU ou EAN."
            ) from erro

        raise

    except Exception:
        con.rollback()
        raise

    finally:
        con.close()


def atualizar_produto(
    produto_id: int,
    dados: dict,
):
    """
    Atualiza os dados cadastrais e comerciais permitidos.

    O estoque mínimo é atualizado na tabela estoque.
    A quantidade atual nunca é modificada por esta operação.
    """

    campos_produto = {
        "sku": "sku",
        "ean": "ean",
        "nome": "nome",
        "categoria": "categoria",
        "descricao": "descricao",
        "preco_custo_centavos": "preco_custo_centavos",
        "preco_venda_centavos": "preco_venda_centavos",
    }

    con = connect()

    try:
        con.execute("BEGIN IMMEDIATE")

        existente = _buscar_produto(con, produto_id)

        if existente is None:
            raise ProdutoNaoEncontradoError(
                "Produto não encontrado."
            )

        campos_atualizar = [
            (campo, coluna)
            for campo, coluna in campos_produto.items()
            if campo in dados
        ]

        if campos_atualizar:
            atribuicoes = [
                f"{coluna} = ?"
                for _, coluna in campos_atualizar
            ]

            valores = [
                dados[campo]
                for campo, _ in campos_atualizar
            ]

            atribuicoes.append(
                "atualizado_em = strftime('%Y-%m-%dT%H:%M:%fZ','now')"
            )

            con.execute(
                f"""
                UPDATE produtos
                SET {", ".join(atribuicoes)}
                WHERE id = ?
                """,
                (*valores, produto_id),
            )

        if "estoque_minimo" in dados:
            con.execute(
                """
                UPDATE estoque
                SET estoque_minimo = ?,
                    atualizado_em = strftime(
                        '%Y-%m-%dT%H:%M:%fZ', 'now'
                    )
                WHERE produto_id = ?
                """,
                (dados["estoque_minimo"], produto_id),
            )

        atualizado = _buscar_produto(con, produto_id)

        con.commit()

        return _produto_para_dict(atualizado)

    except sqlite3.IntegrityError as erro:
        con.rollback()

        mensagem = str(erro)

        if (
            "produtos.sku" in mensagem
            or "produtos.ean" in mensagem
        ):
            raise ProdutoDuplicadoError(
                "Já existe um produto com esse SKU ou EAN."
            ) from erro

        raise

    except Exception:
        con.rollback()
        raise

    finally:
        con.close()
