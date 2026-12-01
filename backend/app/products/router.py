
"""Rotas REST para gerenciamento de produtos."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator, model_validator

from app.auth.permissions import require_permission
from app.products.service import (
    ProdutoDuplicadoError,
    ProdutoNaoEncontradoError,
    atualizar_produto,
    criar_produto,
    listar_produtos,
    obter_produto,
)


router = APIRouter(
    prefix="/produtos",
    tags=["Produtos"],
)


class ProdutoCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sku: str = Field(min_length=1, max_length=80)
    ean: str | None = Field(default=None, max_length=30)
    nome: str = Field(min_length=1, max_length=160)
    categoria: str = Field(min_length=1, max_length=100)
    descricao: str | None = Field(default=None, max_length=1000)

    estoque_minimo: StrictInt = Field(default=0, ge=0)

    preco_custo_centavos: StrictInt | None = Field(default=None, ge=0)
    preco_venda_centavos: StrictInt | None = Field(default=None, ge=0)

    @field_validator("sku", "nome", "categoria")
    @classmethod
    def validar_texto_obrigatorio(cls, valor):
        valor = valor.strip()

        if not valor:
            raise ValueError("Este campo não pode ficar vazio.")

        return valor

    @field_validator("ean", "descricao")
    @classmethod
    def normalizar_texto_opcional(cls, valor):
        if valor is None:
            return None

        valor = valor.strip()

        return valor or None


class ProdutoUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sku: str | None = Field(default=None, max_length=80)
    ean: str | None = Field(default=None, max_length=30)
    nome: str | None = Field(default=None, max_length=160)
    categoria: str | None = Field(default=None, max_length=100)
    descricao: str | None = Field(default=None, max_length=1000)

    estoque_minimo: StrictInt | None = Field(default=None, ge=0)

    preco_custo_centavos: StrictInt | None = Field(default=None, ge=0)
    preco_venda_centavos: StrictInt | None = Field(default=None, ge=0)

    @field_validator("sku", "nome", "categoria")
    @classmethod
    def validar_texto_obrigatorio(cls, valor):
        if valor is None:
            return valor

        valor = valor.strip()

        if not valor:
            raise ValueError("Este campo não pode ficar vazio.")

        return valor

    @field_validator("ean", "descricao")
    @classmethod
    def normalizar_texto_opcional(cls, valor):
        if valor is None:
            return None

        valor = valor.strip()

        return valor or None

    @model_validator(mode="after")
    def validar_campos_enviados(self):
        campos_obrigatorios = {
            "sku",
            "nome",
            "categoria",
            "estoque_minimo",
            "preco_custo_centavos",
            "preco_venda_centavos",
        }

        for campo in campos_obrigatorios.intersection(
            self.model_fields_set
        ):
            if getattr(self, campo) is None:
                raise ValueError(
                    f"O campo {campo} não pode ser nulo."
                )

        return self


def serializar_produto(produto: dict, papel: str):
    """Remove dados comerciais restritos ao ADMIN."""

    resultado = dict(produto)

    if papel != "ADMIN":
        resultado.pop("preco_custo_centavos", None)

    return resultado


def validar_campos_comerciais(dados, usuario):
    """
    OPERADOR não pode enviar preços.
    ADMIN pode informar preços, mas não pode enviá-los como nulos.
    """

    campos_comerciais = {
        "preco_custo_centavos",
        "preco_venda_centavos",
    }

    enviados = campos_comerciais.intersection(
        dados.model_fields_set
    )

    if usuario["papel"] != "ADMIN" and enviados:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Somente ADMIN pode informar ou alterar preços.",
        )

    for campo in enviados:
        if getattr(dados, campo) is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"O campo {campo} não pode ser nulo.",
            )


@router.get("")
def get_produtos(
    usuario=Depends(require_permission("products:read")),
):
    """Lista todos os produtos."""

    produtos = listar_produtos()

    return [
        serializar_produto(produto, usuario["papel"])
        for produto in produtos
    ]


@router.get("/{produto_id}")
def get_produto(
    produto_id: Annotated[int, Field(gt=0)],
    usuario=Depends(require_permission("products:read")),
):
    """Consulta um produto pelo ID."""

    try:
        produto = obter_produto(produto_id)

        return serializar_produto(
            produto,
            usuario["papel"],
        )

    except ProdutoNaoEncontradoError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Produto não encontrado.",
        )



@router.post("", status_code=status.HTTP_201_CREATED)
def post_produto(
    dados: ProdutoCreate,
    usuario=Depends(require_permission("products:write")),
):
    """Cadastra um produto com estoque inicial zero."""

    validar_campos_comerciais(dados, usuario)

    preco_custo = dados.preco_custo_centavos
    preco_venda = dados.preco_venda_centavos

    try:
        produto = criar_produto(
            sku=dados.sku,
            ean=dados.ean,
            nome=dados.nome,
            categoria=dados.categoria,
            descricao=dados.descricao,
            estoque_minimo=dados.estoque_minimo,
            preco_custo_centavos=(
                0 if preco_custo is None else preco_custo
            ),
            preco_venda_centavos=(
                0 if preco_venda is None else preco_venda
            ),
        )

        return serializar_produto(
            produto,
            usuario["papel"],
        )

    except ProdutoDuplicadoError as erro:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(erro),
        )



@router.patch("/{produto_id}")
def patch_produto(
    produto_id: Annotated[int, Field(gt=0)],
    dados: ProdutoUpdate,
    usuario=Depends(require_permission("products:write")),
):
    """Atualiza os dados permitidos de um produto."""

    validar_campos_comerciais(dados, usuario)

    campos = dados.model_dump(exclude_unset=True)

    if not campos:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Informe pelo menos um campo para atualização.",
        )

    try:
        produto = atualizar_produto(
            produto_id,
            campos,
        )

        return serializar_produto(
            produto,
            usuario["papel"],
        )

    except ProdutoNaoEncontradoError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Produto não encontrado.",
        )

    except ProdutoDuplicadoError as erro:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(erro),
        )
