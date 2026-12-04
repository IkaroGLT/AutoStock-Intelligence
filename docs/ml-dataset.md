# AS-07 — Dataset de demanda e baseline

## 1. Fontes e natureza dos dados

- **Natureza: SINTÉTICA.** Não havia histórico real de vendas utilizável para este experimento. Os dados são gerados por `ml/preprocessing/synthetic.py`, com semente fixa 42, e **não representam vendas reais**.
- O gerador cria movimentações brutas (`VENDA`, `ENTRADA`, `AJUSTE`, `PERDA`, `TRANSFERENCIA`) e injeta problemas de qualidade, como duplicidades, cancelamentos, quantidades inválidas ou ausentes, SKU ausente, datas inválidas e formatos de data mistos.
- A demanda sintética utiliza distribuição de Poisson, sazonalidade semanal e anual, tendência leve e demanda intermitente em parte dos produtos.
- Para substituir a fonte por movimentações reais, o fluxo documentado é `py -m ml.preprocessing.build_dataset --raw movimentacoes.csv`, com a natureza configurada como real (`--nature real`).

## 2. Cobertura da execução avaliada

| Item                                |                   Valor |
| ----------------------------------- | ----------------------: |
| Produtos (SKU)                      |                      20 |
| Período                             | 2024-12-01 a 2026-11-30 |
| Dias cobertos                       |                     730 |
| Linhas brutas                       |                  29.450 |
| Vendas válidas após limpeza         |                  26.466 |
| Linhas de demanda diária            |                  14.596 |
| Dias sem venda preenchidos com zero |                     732 |
| Demanda total                       |        147.225 unidades |

Os valores correspondem ao relatório de qualidade e aos metadados associados ao modelo `demand-v1-fd6bc337`.

## 3. Vendas não são todas as movimentações de estoque

Apenas registros com `tipo = VENDA` são considerados demanda. Entradas, ajustes, perdas e transferências são classificados separadamente e não são somados à demanda.

Na execução documentada, foram identificadas 1.829 movimentações que não eram vendas:

| Tipo          |    Linhas |
| ------------- | --------: |
| ENTRADA       |     1.061 |
| TRANSFERENCIA |       337 |
| AJUSTE        |       261 |
| PERDA         |       170 |
| **Total**     | **1.829** |

## 4. Regras de limpeza

Cada linha removida é contabilizada em uma única categoria, na ordem abaixo. O relatório confirma o balanço entre linhas brutas, removidas e válidas.

| #   | Regra                                       |     Linhas |
| --- | ------------------------------------------- | ---------: |
| 1   | Duplicadas                                  |        283 |
| 2   | Não são vendas                              |      1.829 |
| 3   | Canceladas/inválidas pelo status            |        529 |
| 4   | SKU ausente ou vazio                        |         79 |
| 5   | Data inválida ou ausente                    |         53 |
| 6   | Quantidade ausente ou não numérica/infinita |         79 |
| 7   | Quantidade inválida (menor ou igual a zero) |        132 |
|     | **Total removido**                          |  **2.984** |
|     | **Vendas válidas após limpeza**             | **26.466** |
|     | **Total bruto**                             | **29.450** |

Outliers de quantidade (acima de Q3 + 3·IQR) são sinalizados, não removidos: 313 ocorrências nesta execução. O relatório completo é gerado em `ml/data/relatorio_qualidade.json`.

**Validação da limpeza:** os testes comparam a demanda limpa ao gabarito sem ruído do gerador e verificam a correspondência.

## 5. Frequência temporal: diária

A granularidade diária preserva padrões por dia da semana e oferece observações suficientes para o horizonte de previsão de sete dias. Cada SKU começa no seu primeiro dia de venda; dias sem venda são preenchidos com demanda zero.

**Limitação:** uma ruptura de estoque também pode aparecer como dia sem venda, subestimando a demanda real.

## 6. Atributos e prevenção de vazamento

São utilizados `lag_1`, `lag_7`, `lag_14`, médias móveis de 7 e 28 dias, dia da semana (one-hot), mês (seno/cosseno) e dia do mês.

Lags e médias utilizam somente valores anteriores ao dia previsto. A construção vetorizada do treinamento e a construção linha a linha da inferência são verificadas por testes, incluindo teste que altera valores futuros e confirma que os atributos passados permanecem inalterados.

## 7. Divisão cronológica

A divisão é temporal, sem embaralhamento:

| Conjunto  | Intervalo                      | Linhas |
| --------- | ------------------------------ | -----: |
| Treino    | 2024-12-01 a 2026-04-24        |  9.636 |
| Validação | após 2026-04-24 até 2026-08-12 |  2.200 |
| Teste     | após 2026-08-12 até 2026-11-30 |  2.200 |

A divisão mantém a ordem temporal e reserva o teste para a avaliação final.

## 8. Baseline e avaliação

Cinco baselines são avaliados em janelas de sete dias com origem móvel. O baseline selecionado pelo menor WAPE na validação foi a **média móvel de 28 dias (`media_movel_28`)**, com WAPE de 28,1% na validação.

No teste, esse baseline obteve WAPE de 30,3%. O modelo final `hist_gradient_boosting` obteve WAPE de 25,6%. Os resultados completos, incluindo MAE, viés e WAPE do total do horizonte, estão em `docs/ml-avaliacao.md`.

## 9. Reprodutibilidade

A geração do dataset utiliza semente fixa 42. O treinamento registra versão do modelo, fingerprint dos dados, parâmetros, ambiente e divisão temporal em `ml/models/demand_model.json`.

A versão avaliada nesta documentação é `demand-v1-fd6bc337`.

## 10. Limitações

- Os dados são sintéticos e não permitem afirmar que o desempenho será igual com vendas reais.
- Não há variáveis externas como preço, promoção, feriados ou clima.
- Rupturas de estoque não são identificadas e podem censurar a demanda.
- A preparação e a avaliação controladas não eliminam diferenças entre dados sintéticos e o comportamento real da operação.
