
"""Rotas REST para gerenciamento de movimentações de estoque."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator, model_validator

from app.auth.permissions import has_permission, require_permission
from app.stock.history import listar_movimentacoes
from app.stock.service import (
    ChaveIdempotenciaInvalidaError,
    EstoqueNaoEncontradoError,
    MovimentacaoConcorrenteError,
    MovimentacaoError,
    MovimentacaoJaCorrigidaError,
    MovimentacaoNaoElegivelError,
    ProdutoInativoError,
    ProdutoNaoEncontradoError,
    ReferenciaExternaDuplicadaError,
    SaldoEsperadoDivergenteError,
    SaldoInsuficienteError,
    corrigir_movimentacao,
    movimentar_estoque,
    previa_correcao_movimentacao,
)


router = APIRouter(
    prefix="/movimentacoes",
    tags=["Movimentações"],
)


class MovimentacaoCreate(BaseModel):
    """Dados necessários para registrar uma movimentação manual."""

    model_config = ConfigDict(extra="forbid")

    produto_id: StrictInt = Field(gt=0)
    tipo: Literal["ENTRADA", "SAIDA", "AJUSTE"]
    quantidade: StrictInt = Field(ge=0)
    motivo: str = Field(min_length=1, max_length=500)

    @field_validator("motivo")
    @classmethod
    def validar_motivo(cls, valor):
        valor = valor.strip()

        if not valor:
            raise ValueError("O motivo não pode ficar vazio.")

        return valor

    @model_validator(mode="after")
    def validar_quantidade(self):
        if self.tipo in {"ENTRADA", "SAIDA"} and self.quantidade <= 0:
            raise ValueError(
                "Entradas e saídas devem possuir quantidade maior que zero."
            )

        return self


class CorrecaoCreate(BaseModel):
    """Dados necessários para confirmar uma correção RF-13."""

    model_config = ConfigDict(extra="forbid")

    quantidade_correta: StrictInt = Field(ge=0)
    justificativa: str = Field(min_length=1, max_length=500)
    saldo_esperado: StrictInt = Field(ge=0)

    @field_validator("justificativa")
    @classmethod
    def validar_justificativa(cls, valor):
        valor = valor.strip()

        if not valor:
            raise ValueError("A justificativa não pode ficar vazia.")

        return valor


def tratar_erro_movimentacao(erro):
    """Converte exceções do serviço em respostas HTTP."""

    if isinstance(erro, ProdutoNaoEncontradoError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(erro),
        )

    if isinstance(erro, EstoqueNaoEncontradoError):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(erro),
        )

    if isinstance(
        erro,
        (
            SaldoInsuficienteError,
            ReferenciaExternaDuplicadaError,
            MovimentacaoConcorrenteError,
            ProdutoInativoError,
            MovimentacaoJaCorrigidaError,
            SaldoEsperadoDivergenteError,
            ChaveIdempotenciaInvalidaError,
        ),
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(erro),
        )

    if isinstance(erro, MovimentacaoNaoElegivelError):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(erro),
        )

    if isinstance(erro, ValueError):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(erro),
        )

    if isinstance(erro, MovimentacaoError):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(erro),
        )

    raise erro


@router.get("")
def get_movimentacoes(
    usuario=Depends(require_permission("stock:history:read")),
):
    """Lista o histórico de movimentações."""

    return listar_movimentacoes()


@router.post("", status_code=status.HTTP_201_CREATED)
def post_movimentacao(
    dados: MovimentacaoCreate,
    usuario=Depends(require_permission("stock:movement:create")),
):
    """Registra uma movimentação manual de estoque."""

    if (
        dados.tipo == "AJUSTE"
        and not has_permission(
            usuario["papel"],
            "stock:adjustment:create",
        )
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Você não possui permissão para ajustar o estoque.",
        )

    try:
        return movimentar_estoque(
            produto_id=dados.produto_id,
            tipo=dados.tipo,
            quantidade=dados.quantidade,
            motivo=dados.motivo,
            origem="manual",
            referencia_externa=None,
        )

    except Exception as erro:
        tratar_erro_movimentacao(erro)


@router.get("/{movimentacao_id}/correcao/previa")
def get_previa_correcao(
    movimentacao_id: Annotated[int, Field(gt=0)],
    quantidade_correta: Annotated[int, Query(ge=0)],
    usuario=Depends(require_permission("stock:correction:create")),
):
    """Calcula a prévia de uma correção sem alterar o banco."""

    try:
        return previa_correcao_movimentacao(
            movimentacao_id=movimentacao_id,
            quantidade_correta=quantidade_correta,
        )

    except Exception as erro:
        tratar_erro_movimentacao(erro)


@router.post("/{movimentacao_id}/correcao")
def post_correcao(
    movimentacao_id: Annotated[int, Field(gt=0)],
    dados: CorrecaoCreate,
    idempotency_key: Annotated[
        str,
        Header(
            alias="Idempotency-Key",
            min_length=1,
            max_length=128,
        ),
    ],
    usuario=Depends(require_permission("stock:correction:create")),
):
    """Confirma uma correção RF-13 com idempotência."""

    try:
        resposta, repeticao = corrigir_movimentacao(
            movimentacao_id=movimentacao_id,
            quantidade_correta=dados.quantidade_correta,
            justificativa=dados.justificativa,
            saldo_esperado=dados.saldo_esperado,
            usuario_id=usuario["id"],
            chave_idempotencia=idempotency_key,
        )

        return JSONResponse(
            status_code=(
                status.HTTP_200_OK
                if repeticao
                else status.HTTP_201_CREATED
            ),
            content=resposta,
        )

    except Exception as erro:
        tratar_erro_movimentacao(erro)
