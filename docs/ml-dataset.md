# AS-07 — Dataset de demanda e baseline

## 1. Fontes e natureza dos dados
- **Natureza: SINTÉTICA.** Não havia, no repositório, histórico real de vendas utilizável. Os dados são
  gerados por `ml/preprocessing/synthetic.py` (semente fixa 42) e **não representam vendas reais**.
- O gerador cria movimentações brutas (`VENDA`, `ENTRADA`, `AJUSTE`, `PERDA`, `TRANSFERENCIA`) e injeta
  problemas de qualidade realistas: duplicidades, cancelamentos, quantidades zero/negativas/ausentes,
  SKU ausente, datas inválidas e formatos de data mistos (`aaaa-mm-dd` e `dd/mm/aaaa`).
- Demanda sintética: Poisson com sazonalidade semanal e anual, tendência leve e ~15% de produtos com demanda
  intermitente.
- **Trocar por dados reais:** `py -m ml.preprocessing.build_dataset --raw movimentacoes.csv` e treinar com `--nature real`.

## 2. Cobertura (execução padrão)
| Item | Valor |
|---|---|
| Produtos (SKU) | 20 |
| Período | 2024-11-10 a 2026-11-09 (730 dias) |
| Linhas brutas | 29.499 |
| Vendas válidas após limpeza | 26.526 |
| Linhas de demanda diária | 14.595 (dias sem venda = 0: 741) |

## 3. Vendas ≠ movimentações de estoque
Apenas `tipo = VENDA` é demanda. Entradas, ajustes, perdas e transferências são separados e **nunca** somados
à demanda (1.813 linhas nesta execução: ENTRADA 1.036, TRANSFERENCIA 349, AJUSTE 263, PERDA 165).

## 4. Regras de limpeza (`ml/preprocessing/cleaning.py`)
Cada linha é contada em uma única categoria, na ordem abaixo, e o relatório confere o balanço
(`brutas = removidas + válidas`).

| # | Regra | Linhas |
|---|---|---|
| 1 | Duplicadas (mesmo `movimentacao_id`, ou linha idêntica se sem id) | 283 |
| 2 | Não é venda (ver seção 3) | 1.813 |
| 3 | Canceladas/inválidas pelo `status` | 531 |
| 4 | SKU ausente ou vazio | 80 |
| 5 | Data inválida ou ausente | 53 |
| 6 | Quantidade ausente, não numérica ou infinita | 80 |
| 7 | Quantidade ≤ 0 | 133 |

Outliers (quantidade > Q3 + 3·IQR) são apenas **sinalizados** (338), não removidos.
Relatório completo gerado em `ml/data/relatorio_qualidade.json`.

**Validação da limpeza:** nos testes, a demanda limpa é comparada ao gabarito sem ruído do gerador e coincide exatamente.

## 5. Frequência temporal: diária
- O horizonte pedido é de 7 dias: agregação semanal daria uma única observação por horizonte.
- O padrão por dia da semana é forte em varejo e se perderia na agregação semanal.
- Cada SKU começa no seu primeiro dia de venda; dias sem venda viram demanda 0 (**limitação:** rupturas de
  estoque também aparecem como 0 e podem subestimar a demanda real).

## 6. Atributos (sem vazamento do futuro)
`lag_1, lag_7, lag_14`, médias móveis de 7 e 28 dias, dia da semana (one-hot), mês (seno/cosseno) e dia do mês.
Lags e médias usam apenas valores **anteriores** ao dia previsto. O cálculo vetorizado (treino) e o linha a linha
(inferência) são idênticos, o que é verificado por testes (incluindo um teste que altera o futuro e confirma que os
atributos passados não mudam).

## 7. Divisão cronológica (sem embaralhar)
70% / 15% / 15% das datas: treino 2024-11-10 → 2026-04-03; validação → 2026-07-22; teste → 2026-11-09.

## 8. Baseline e avaliação
Cinco baselines são avaliados em janelas não sobrepostas de 7 dias (origem móvel). O escolhido é o de menor WAPE
na validação: **média móvel de 28 dias**. Métricas: MAE, WAPE, viés e WAPE do total acumulado de 7 dias. Resultados e
limitações em `docs/ml-avaliacao.md`.

## 9. Reprodutibilidade
`py -m ml.preprocessing.build_dataset` com a mesma semente produz o mesmo dataset; o treino é determinístico
(mesma versão de modelo e mesmas métricas em execuções repetidas, verificado por teste).

## 10. Limitações
Dados sintéticos; sem preço, promoção, feriados ou clima; demanda censurada por ruptura não tratada; a preparação
dos dados não garante, por si só, previsões confiáveis com dados reais.
