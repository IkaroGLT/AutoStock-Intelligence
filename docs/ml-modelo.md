# AS-08 — Modelo de previsão de demanda, API e dashboard

## 1. Algoritmos comparados

Regressão Linear, Random Forest e HistGradientBoosting foram avaliados sobre os mesmos atributos temporais e comparados ao baseline definido na AS-07.

A previsão é **recursiva**: cada dia previsto alimenta o cálculo do dia seguinte. As quantidades previstas são limitadas a valores não negativos.

A avaliação utiliza o mesmo fluxo de previsão empregado pela inferência.

## 2. Treinamento e seleção

1. Os dados são separados cronologicamente em treino, validação e teste.
2. Os candidatos são treinados somente no conjunto de treino.
3. A seleção utiliza o menor WAPE na validação, em janelas de sete dias.
4. O modelo selecionado é reajustado com treino + validação e avaliado uma única vez no conjunto de teste.
5. Parâmetros, semente, divisão, métricas, ambiente e versão são registrados nos metadados.

O modelo selecionado foi **HistGradientBoosting** (`hist_gradient_boosting`), com versão `demand-v1-fd6bc337`, semente 42 e horizonte avaliado de sete dias. O treinamento foi registrado em 2026-12-01.

Resultados completos: `docs/ml-avaliacao.md`.

### Resultado final no teste

| Métrica                           | HistGradientBoosting | Baseline: média móvel 28 dias |
| --------------------------------- | -------------------: | ----------------------------: |
| MAE                               |                2,381 |                         2,810 |
| WAPE diário                       |            **25,6%** |                         30,3% |
| Viés                              |                -0,2% |          aproximadamente 0,0% |
| WAPE do total acumulado de 7 dias |                 9,7% |                         10,3% |

Na validação, o HistGradientBoosting obteve WAPE de 23,2%, enquanto o melhor baseline obteve 28,1%. O modelo foi selecionado com base na validação e superou o baseline também no teste desta execução.

**Interpretação:** o resultado indica melhora experimental nas métricas avaliadas com o dataset sintético. Não comprova desempenho equivalente com dados reais nem deve ser apresentado como garantia de acurácia operacional.

## 3. Endpoint

- `GET /previsoes/{produto_id}?dias=7` — consulta a previsão de um produto, com autenticação.
- `GET /previsoes` — lista produtos com previsão disponível.

O parâmetro `dias` aceita valores entre 1 e 14, com padrão 7. Horizontes superiores a sete dias devem ser apresentados com aviso, pois a avaliação experimental foi realizada para sete dias.

Resposta de sucesso: `produto_id`, `horizonte_dias`, `previsoes[{data, quantidade_estimada}]`, `total_estimado`, `versao_modelo`, `algoritmo`, `gerado_em`, `ultima_data_historico`, `dados_sinteticos`, `avisos`, `historico` (últimos 30 dias) e `reposicao`.

| Status | Código                        | Quando                                                     |
| ------ | ----------------------------- | ---------------------------------------------------------- |
| 401    | Da autenticação               | Sem autenticação                                           |
| 404    | `PRODUTO_NAO_ENCONTRADO`      | Produto inexistente                                        |
| 422    | `HISTORICO_INSUFICIENTE`      | Menos de 28 dias de histórico ou menos de 5 dias com venda |
| 422    | Validação                     | Parâmetro `dias` fora do intervalo 1–14                    |
| 503    | `MODELO_INDISPONIVEL`         | Modelo ausente ou incompatível                             |
| 503    | `FONTE_DE_DADOS_INDISPONIVEL` | Fonte ausente ou com esquema incompatível                  |
| 500    | `FALHA_INFERENCIA`            | Falha genérica durante a inferência                        |

A inferência não deve retornar quantidades negativas.

## 4. Apoio à reposição

A resposta compara estoque atual, demanda prevista no horizonte e estoque mínimo, classificando a situação como:

- `OK`: estoque projetado suficiente;
- `ATENCAO`: estoque projetado abaixo do mínimo;
- `REPOR`: ruptura prevista;
- `INDISPONIVEL`: não há dados suficientes para avaliar.

A funcionalidade é apoio à decisão: **não realiza compras nem movimentações automaticamente**. Não considera prazo de reposição do fornecedor nem estoque de segurança.

## 5. Dashboard

A interface de previsões apresenta histórico recente e previsão no mesmo gráfico, total estimado, data de geração, versão do modelo, tabela diária, situação de reposição e avisos.

As previsões são identificadas como estimativas. Quando os dados são sintéticos, a interface deve deixar essa natureza explícita. Histórico insuficiente e indisponibilidade do modelo possuem mensagens próprias.

## 6. Configuração e integração

A integração utiliza o backend FastAPI e o frontend React do projeto. Para reproduzir o treinamento a partir da raiz do repositório:

```bash
py -m ml.preprocessing.build_dataset
py -m ml.training.train --report docs/ml-avaliacao.md
```

A fonte padrão documentada é `AUTOSTOCK_FORECAST_SOURCE=csv`, utilizando o dataset preparado pelo módulo ML. A opção SQLite (`sqlite`) depende de mapeamento compatível com o esquema efetivo do banco em `backend/app/previsoes/providers.py`.

A API deve permanecer autenticada nas rotas de previsão. A configuração de CORS deve permitir a origem utilizada pelo frontend local.

## 7. Testes

O módulo ML possui testes para limpeza, atributos, prevenção de vazamento, divisão temporal, métricas, baselines, avaliação, reprodutibilidade do treino, serviço de inferência, histórico insuficiente, falhas, valores não negativos, modelo ausente/corrompido e apoio à reposição.

Também existem testes de integração no backend para provedores, contrato de resposta e endpoints de previsão.

A execução compartilhada mais recente do conjunto de testes ML reportou 52 testes aprovados.

## 8. Limitações

- Os dados utilizados são sintéticos; não há garantia de desempenho em vendas reais.
- A previsão recursiva pode acumular erro ao longo do horizonte.
- O desempenho foi avaliado para sete dias; resultados para horizontes maiores não estão validados por esse experimento.
- Não são consideradas variáveis externas como preço, promoção, feriados ou clima.
- Rupturas de estoque podem fazer a demanda observada subestimar a demanda real.
- A previsão é uma estimativa, não uma garantia de venda ou disponibilidade.
