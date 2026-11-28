# Avaliação do modelo de previsão de demanda (AS-07 / AS-08)

> Gerado automaticamente por `py -m ml.training.train --report`. Versão do modelo: `demand-v1-37826305`.

## Dados
- Natureza dos dados: **sintetica** (sintéticos: NÃO representam vendas reais)
- Produtos (SKU): 20 | Linhas de demanda diária: 14595
- Período: 2024-11-10 a 2026-11-09

## Divisão cronológica
- Treino: 2024-11-10 a 2026-04-03 (9635 linhas)
- Validação: após 2026-04-03 até 2026-07-22 (2200 linhas)
- Teste: após 2026-07-22 até 2026-11-09 (2200 linhas)

## Baselines (janelas de 7 dias)
Validação:

| Modelo | MAE | WAPE | Viés | WAPE do total 7d |
|---|---|---|---|---|
| ingenuo_ultimo_valor | 4.818 | 40.0% | 19.8% | 30.2% |
| sazonal_ingenuo_7 | 3.744 | 31.1% | 1.6% | 11.8% |
| media_movel_7 | 3.473 | 28.8% | 1.6% | 11.8% |
| media_movel_28 | 3.386 | 28.1% | 3.3% | 9.6% |
| media_historica | 3.636 | 30.2% | -15.8% | 17.4% |

Teste:

| Modelo | MAE | WAPE | Viés | WAPE do total 7d |
|---|---|---|---|---|
| ingenuo_ultimo_valor | 3.328 | 35.7% | 0.2% | 24.5% |
| sazonal_ingenuo_7 | 3.181 | 34.1% | 0.5% | 12.0% |
| media_movel_7 | 2.784 | 29.8% | 0.5% | 12.0% |
| media_movel_28 | 2.727 | 29.2% | 2.1% | 10.0% |
| media_historica | 2.841 | 30.4% | 9.4% | 12.6% |

Baseline escolhido (menor WAPE na validação): **media_movel_28**.

## Candidatos de ML (treinados só no treino, avaliados na validação)

| Modelo | MAE | WAPE | Viés | WAPE do total 7d |
|---|---|---|---|---|
| regressao_linear | 2.839 | 23.6% | 1.6% | 9.3% |
| random_forest | 2.753 | 22.9% | 1.4% | 9.6% |
| hist_gradient_boosting | 2.739 | 22.7% | 0.4% | 9.7% |

Modelo escolhido: **hist_gradient_boosting**.

## Resultado final no teste

| Modelo | MAE | WAPE | Viés | WAPE do total 7d |
|---|---|---|---|---|
| hist_gradient_boosting (final) | 2.343 | 25.1% | 0.4% | 10.2% |
| media_movel_28 (baseline) | 2.727 | 29.2% | 2.1% | 10.0% |

O candidato 'hist_gradient_boosting' teve o menor WAPE na validação (22.7%). O melhor baseline na validação foi 'media_movel_28' (28.1%). No teste, o modelo final obteve WAPE 25.1% contra 29.2% do baseline. No total acumulado do horizonte, o WAPE foi 10.2% (modelo) contra 10.0% (baseline). O modelo supera o baseline no teste (WAPE diário).

## Verificações de vazamento temporal
- treino_termina_antes_da_validacao: OK
- validacao_termina_antes_do_teste: OK
- conjuntos_nao_vazios: OK
- atributos_usam_apenas_passado: OK
- todas_ok: OK

## Limitações
- Dados sintéticos: o desempenho real dependerá de vendas reais.
- Dias sem venda são tratados como demanda 0; rupturas de estoque podem subestimar a demanda verdadeira.
- Não há variáveis externas (preço, promoção, feriados, clima).
- A previsão é recursiva: o erro tende a crescer com o horizonte.
- A previsão é uma estimativa, não uma garantia de venda.
