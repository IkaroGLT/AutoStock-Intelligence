# Avaliação do modelo de previsão de demanda (AS-07 / AS-08)

> Gerado automaticamente por `py -m ml.training.train --report`. Versão do modelo: `demand-v1-fd6bc337`.

## Dados
- Natureza dos dados: **sintetica** (sintéticos: NÃO representam vendas reais)
- Produtos (SKU): 20 | Linhas de demanda diária: 14596
- Período: 2024-12-01 a 2026-11-30

## Divisão cronológica
- Treino: 2024-12-01 a 2026-04-24 (9636 linhas)
- Validação: após 2026-04-24 até 2026-08-12 (2200 linhas)
- Teste: após 2026-08-12 até 2026-11-30 (2200 linhas)

## Baselines (janelas de 7 dias)
Validação:

| Modelo | MAE | WAPE | Viés | WAPE do total 7d |
|---|---|---|---|---|
| ingenuo_ultimo_valor | 4.387 | 38.9% | 16.3% | 28.3% |
| sazonal_ingenuo_7 | 3.562 | 31.6% | 1.6% | 12.2% |
| media_movel_7 | 3.253 | 28.8% | 1.6% | 12.2% |
| media_movel_28 | 3.172 | 28.1% | 4.2% | 10.1% |
| media_historica | 3.218 | 28.5% | -9.9% | 13.6% |

Teste:

| Modelo | MAE | WAPE | Viés | WAPE do total 7d |
|---|---|---|---|---|
| ingenuo_ultimo_valor | 3.590 | 38.6% | -3.7% | 27.3% |
| sazonal_ingenuo_7 | 3.245 | 34.9% | -0.2% | 12.8% |
| media_movel_7 | 2.890 | 31.1% | -0.2% | 12.8% |
| media_movel_28 | 2.810 | 30.3% | -0.0% | 10.3% |
| media_historica | 2.930 | 31.6% | 9.2% | 12.1% |

Baseline escolhido (menor WAPE na validação): **media_movel_28**.

## Candidatos de ML (treinados só no treino, avaliados na validação)

| Modelo | MAE | WAPE | Viés | WAPE do total 7d |
|---|---|---|---|---|
| regressao_linear | 2.737 | 24.3% | 1.2% | 9.7% |
| random_forest | 2.641 | 23.4% | 1.8% | 9.7% |
| hist_gradient_boosting | 2.619 | 23.2% | 1.0% | 9.5% |

Modelo escolhido: **hist_gradient_boosting**.

## Resultado final no teste

| Modelo | MAE | WAPE | Viés | WAPE do total 7d |
|---|---|---|---|---|
| hist_gradient_boosting (final) | 2.381 | 25.6% | -0.2% | 9.7% |
| media_movel_28 (baseline) | 2.810 | 30.3% | -0.0% | 10.3% |

O candidato 'hist_gradient_boosting' teve o menor WAPE na validação (23.2%). O melhor baseline na validação foi 'media_movel_28' (28.1%). No teste, o modelo final obteve WAPE 25.6% contra 30.3% do baseline. No total acumulado do horizonte, o WAPE foi 9.7% (modelo) contra 10.3% (baseline). O modelo supera o baseline no teste (WAPE diário).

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
