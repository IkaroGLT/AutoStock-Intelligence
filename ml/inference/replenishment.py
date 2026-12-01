"""Apoio ao planejamento de reposição (AS-08, Módulo 7).

É uma avaliação INDICATIVA de apoio à decisão. Não faz compras automáticas.
"""
from __future__ import annotations

import math
from typing import Optional


def avaliar_reposicao(
    estoque_atual: Optional[float],
    estoque_minimo: Optional[float],
    demanda_prevista: float,
    horizonte_dias: int,
    prazo_reposicao_dias: Optional[int] = None,
) -> dict:
    """Compara estoque, demanda prevista e estoque mínimo.

    status:
      - ``REPOR``: o estoque projetado fica negativo (ruptura prevista).
      - ``ATENCAO``: o estoque projetado fica abaixo do mínimo.
      - ``OK``: o estoque projetado permanece em ou acima do mínimo.
      - ``INDISPONIVEL``: não há dados de estoque para calcular.
    """
    if demanda_prevista < 0 or horizonte_dias < 1:
        raise ValueError("Demanda prevista deve ser >= 0 e o horizonte >= 1.")
    limitations = [
        "Estimativa indicativa: não executa nem aprova compras.",
        "Não considera estoque de segurança nem variabilidade da demanda além da previsão pontual.",
    ]
    if prazo_reposicao_dias is None:
        limitations.append("Prazo de reposição do fornecedor não cadastrado: o cálculo usa apenas o horizonte da previsão.")
    if estoque_atual is None:
        return {
            "status": "INDISPONIVEL",
            "mensagem": "Estoque atual indisponível; não é possível avaliar a reposição.",
            "limitacoes": limitations,
        }
    if estoque_atual < 0:
        raise ValueError("Estoque atual não pode ser negativo.")
    if estoque_minimo is None:
        limitations.append("Estoque mínimo não cadastrado: só é possível avaliar ruptura prevista.")
    minimum = 0.0 if estoque_minimo is None else float(estoque_minimo)
    if minimum < 0:
        raise ValueError("Estoque mínimo não pode ser negativo.")

    projected = float(estoque_atual) - float(demanda_prevista)
    suggested = max(0.0, minimum - projected)
    if projected < 0:
        status, msg = "REPOR", "Ruptura prevista dentro do horizonte: a demanda estimada supera o estoque atual."
    elif projected < minimum:
        status, msg = "ATENCAO", "O estoque projetado ficará abaixo do mínimo cadastrado."
    else:
        status, msg = "OK", "O estoque atual cobre a demanda estimada e mantém o mínimo."
    return {
        "status": status,
        "mensagem": msg,
        "estoque_atual": float(estoque_atual),
        "estoque_minimo": None if estoque_minimo is None else float(estoque_minimo),
        "demanda_prevista_horizonte": round(float(demanda_prevista), 2),
        "estoque_projetado": round(projected, 2),
        "quantidade_sugerida": int(math.ceil(suggested)) if suggested > 0 else 0,
        "horizonte_dias": int(horizonte_dias),
        "limitacoes": limitations,
    }
