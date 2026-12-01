
"""Rotas REST para consulta de previsões de demanda."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query

from app.auth.permissions import require_permission

from app.previsoes.service import (
    DatasetNotAvailableError,
    ProdutoNaoEncontradoError,
    listar_previsoes,
    obter_previsao,
)

from ml.inference.service import (
    ForecastError,
    ModelNotAvailableError,
)


router = APIRouter(
    prefix="/previsoes",
    tags=["Previsões"],
)


def tratar_erro_previsao(erro):
    """Converte erros do serviço em respostas HTTP."""

    if isinstance(erro, ProdutoNaoEncontradoError):
        raise HTTPException(
            status_code=404,
            detail=str(erro),
        )

    if isinstance(
        erro,
        (
            DatasetNotAvailableError,
            ModelNotAvailableError,
        ),
    ):
        raise HTTPException(
            status_code=503,
            detail=str(erro),
        )

    if isinstance(erro, ForecastError):
        raise HTTPException(
            status_code=422,
            detail={
                "codigo": erro.codigo,
                "mensagem": erro.mensagem,
                "detalhes": erro.detalhes,
            },
        )

    raise erro


@router.get("")
def get_previsoes(
    dias: Annotated[int, Query(ge=1, le=14)] = 7,
    usuario=Depends(require_permission("forecast:read")),
):
    """Lista as previsões de demanda dos produtos associados."""

    try:
        return listar_previsoes(dias=dias)

    except Exception as erro:
        tratar_erro_previsao(erro)


@router.get("/{produto_id}")
def get_previsao_produto(
    produto_id: Annotated[int, Path(gt=0)],
    dias: Annotated[int, Query(ge=1, le=14)] = 7,
    usuario=Depends(require_permission("forecast:read")),
):
    """Consulta a previsão de demanda de um produto."""

    try:
        return obter_previsao(
            produto_id=produto_id,
            dias=dias,
        )

    except Exception as erro:
        tratar_erro_previsao(erro)
