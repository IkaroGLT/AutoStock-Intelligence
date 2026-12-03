# RelatÃ³rio Experimental â€” Machine Learning no AutoStock Intelligence

**Projeto:** AutoStock Intelligence
**Issues relacionadas:** AS-07 (preparaÃ§Ã£o de dados e baseline) e AS-08 (modelo e integraÃ§Ã£o)
**AtualizaÃ§Ã£o:** 03/12/2026
**Status:** experimento de previsÃ£o treinado e avaliado com dados sintÃ©ticos; validaÃ§Ã£o com vendas reais ainda pendente.

## 1. Objetivo

Investigar mÃ©todos de previsÃ£o de demanda e sua utilizaÃ§Ã£o como apoio ao planejamento de reposiÃ§Ã£o de estoque. O experimento compara algoritmos de Machine Learning a um baseline, utilizando separaÃ§Ã£o temporal para avaliar o desempenho em dados posteriores aos utilizados no treinamento.

O relatÃ³rio distingue resultados experimentais com dados sintÃ©ticos de evidÃªncias que somente poderiam ser obtidas com dados reais da operaÃ§Ã£o.

## 2. Dados utilizados

O conjunto foi gerado por `ml/preprocessing/synthetic.py`, com semente fixa 42. Portanto, **os dados sÃ£o sintÃ©ticos e nÃ£o representam vendas reais**.

| CaracterÃ­stica                      |               Resultado |
| ----------------------------------- | ----------------------: |
| Produtos (SKU)                      |                      20 |
| PerÃ­odo                             | 01/12/2024 a 30/11/2026 |
| Linhas brutas de movimentaÃ§Ã£o       |                  29.450 |
| Vendas vÃ¡lidas apÃ³s limpeza         |                  26.466 |
| Registros de demanda diÃ¡ria         |                  14.596 |
| Dias sem venda preenchidos com zero |                     732 |
| Demanda total                       |        147.225 unidades |

Somente movimentaÃ§Ãµes classificadas como `VENDA` compÃµem a demanda. Entradas, ajustes, perdas e transferÃªncias sÃ£o tratados separadamente.

Na limpeza, foram removidas 283 duplicidades, 1.829 movimentaÃ§Ãµes que nÃ£o eram vendas, 529 registros cancelados/invÃ¡lidos, 79 registros sem SKU, 53 com data invÃ¡lida, 79 com quantidade ausente ou nÃ£o numÃ©rica e 132 com quantidade menor ou igual a zero.

O relatÃ³rio de qualidade confirmou o balanÃ§o:

29.450 linhas brutas = 2.984 removidas + 26.466 vendas vÃ¡lidas.

Outros 313 outliers foram sinalizados, nÃ£o removidos.

## 3. PreparaÃ§Ã£o e metodologia

A sÃ©rie foi agregada em frequÃªncia diÃ¡ria. Foram utilizados os atributos `lag_1`, `lag_7`, `lag_14`, mÃ©dias mÃ³veis de 7 e 28 dias, dia da semana, componentes sazonais do mÃªs e dia do mÃªs.

Os atributos utilizam somente informaÃ§Ãµes anteriores ao dia previsto. A divisÃ£o dos dados respeitou a ordem cronolÃ³gica, sem embaralhamento:

| Conjunto  | Intervalo                      | Registros |
| --------- | ------------------------------ | --------: |
| Treino    | 01/12/2024 a 24/04/2026        |     9.636 |
| ValidaÃ§Ã£o | apÃ³s 24/04/2026 atÃ© 12/08/2026 |     2.200 |
| Teste     | apÃ³s 12/08/2026 atÃ© 30/11/2026 |     2.200 |

Foram comparados RegressÃ£o Linear, Random Forest e HistGradientBoosting. Cinco baselines foram avaliados; a mÃ©dia mÃ³vel de 28 dias foi selecionada como baseline por apresentar o menor WAPE na validaÃ§Ã£o.

Os candidatos foram treinados no conjunto de treino e selecionados pela validaÃ§Ã£o. O modelo escolhido foi reajustado com treino e validaÃ§Ã£o e avaliado no conjunto de teste, que nÃ£o foi utilizado para seleÃ§Ã£o.

## 4. Modelo selecionado

O modelo selecionado foi **HistGradientBoosting** (`hist_gradient_boosting`).

| InformaÃ§Ã£o                     | Valor                |
| ------------------------------ | -------------------- |
| VersÃ£o                         | `demand-v1-fd6bc337` |
| Data de treinamento registrada | 01/12/2026           |
| Semente                        | 42                   |
| Horizonte avaliado             | 7 dias               |
| Python                         | 3.14.6               |
| scikit-learn                   | 1.9.1                |
| pandas                         | 3.1.2                |
| NumPy                          | 2.5.5                |

Na validaÃ§Ã£o, o HistGradientBoosting obteve WAPE de 23,2%, inferior aos 23,4% do Random Forest e 24,3% da RegressÃ£o Linear. O baseline selecionado obteve WAPE de 28,1% na validaÃ§Ã£o.

## 5. Resultados no conjunto de teste

| MÃ©trica                           | HistGradientBoosting | Baseline: mÃ©dia mÃ³vel 28 dias |
| --------------------------------- | -------------------: | ----------------------------: |
| MAE                               |                2,381 |                         2,810 |
| WAPE diÃ¡rio                       |            **25,6%** |                         30,3% |
| ViÃ©s                              |                -0,2% |          aproximadamente 0,0% |
| WAPE do total acumulado de 7 dias |                 9,7% |                         10,3% |

O WAPE diÃ¡rio do modelo foi aproximadamente 4,7 pontos percentuais menor que o do baseline. O WAPE do total acumulado de sete dias tambÃ©m foi menor no modelo, com diferenÃ§a de 0,6 ponto percentual.

Esses resultados indicam que, **nesta execuÃ§Ã£o experimental com dados sintÃ©ticos**, o modelo superou o baseline nas mÃ©tricas apresentadas. NÃ£o demonstram que o mesmo desempenho serÃ¡ obtido com vendas reais, nem comprovam generalizaÃ§Ã£o para outros contextos operacionais.

## 6. VerificaÃ§Ãµes de vazamento temporal

As verificaÃ§Ãµes registradas nos metadados do modelo foram aprovadas:

- treino termina antes da validaÃ§Ã£o: OK;
- validaÃ§Ã£o termina antes do teste: OK;
- conjuntos nÃ£o vazios: OK;
- atributos utilizam somente informaÃ§Ãµes passadas: OK.

O relatÃ³rio de avaliaÃ§Ã£o registra `todas_ok: true`.

## 7. IntegraÃ§Ã£o e demonstraÃ§Ã£o

O modelo possui integraÃ§Ã£o com o fluxo de previsÃ£o do AutoStock Intelligence. A API disponibiliza consulta de previsÃµes por produto e listagem de produtos com previsÃ£o disponÃ­vel. A resposta inclui horizonte, quantidades estimadas, versÃ£o do modelo, histÃ³rico e informaÃ§Ãµes de apoio Ã  reposiÃ§Ã£o.

A funcionalidade de reposiÃ§Ã£o Ã© informativa e nÃ£o realiza compras ou movimentaÃ§Ãµes automaticamente. A previsÃ£o deve ser apresentada como estimativa e acompanhada de avisos sobre a natureza sintÃ©tica dos dados e eventuais limitaÃ§Ãµes do histÃ³rico.

A existÃªncia da integraÃ§Ã£o no ambiente local nÃ£o significa que o artefato do modelo e os dados estejam automaticamente disponÃ­veis em todos os ambientes de execuÃ§Ã£o ou de CI.

## 8. Testes e reprodutibilidade

A execuÃ§Ã£o compartilhada mais recente do conjunto de testes ML reportou 52 testes aprovados. Os testes abrangem preparaÃ§Ã£o, atributos, vazamento, divisÃ£o temporal, mÃ©tricas, baselines, avaliaÃ§Ã£o, treinamento reproduzÃ­vel e inferÃªncia.

A versÃ£o, o fingerprint dos dados, parÃ¢metros, semente, divisÃ£o temporal, mÃ©tricas e ambiente estÃ£o registrados em `ml/models/demand_model.json`.

O relatÃ³rio experimental correspondente estÃ¡ em `docs/ml-avaliacao.md`.

## 9. LimitaÃ§Ãµes e ameaÃ§as Ã  validade

- **Dados sintÃ©ticos:** nÃ£o representam necessariamente a distribuiÃ§Ã£o e a dinÃ¢mica das vendas reais.
- **Ruptura de estoque:** dias sem venda sÃ£o preenchidos com zero; uma ruptura pode ocultar demanda nÃ£o atendida.
- **VariÃ¡veis externas:** preÃ§o, promoÃ§Ãµes, feriados e clima nÃ£o sÃ£o incluÃ­dos.
- **PrevisÃ£o recursiva:** erros podem se acumular ao longo do horizonte.
- **Horizonte:** a avaliaÃ§Ã£o apresentada cobre sete dias; nÃ£o valida automaticamente horizontes maiores.
- **GeneralizaÃ§Ã£o:** Ã© necessÃ¡rio avaliar o modelo com histÃ³rico real, representativo e autorizado antes de atribuir desempenho operacional.

## 10. ConclusÃ£o

O projeto possui um fluxo experimental de preparaÃ§Ã£o de dados, comparaÃ§Ã£o com baseline, treinamento, avaliaÃ§Ã£o temporal e integraÃ§Ã£o de um modelo HistGradientBoosting.

Na execuÃ§Ã£o documentada, o modelo apresentou WAPE diÃ¡rio de 25,6% no teste, contra 30,3% do baseline de mÃ©dia mÃ³vel de 28 dias.

O resultado Ã© positivo dentro do experimento sintÃ©tico, mas nÃ£o comprova desempenho em vendas reais. A prÃ³xima validaÃ§Ã£o cientÃ­fica e operacional deve utilizar dados reais autorizados, repetir a avaliaÃ§Ã£o temporal e comparar os resultados com um baseline adequado Ã  operaÃ§Ã£o.

## 11. EvidÃªncias de referÃªncia

- `docs/ml-avaliacao.md`: mÃ©tricas, comparaÃ§Ã£o de baselines e candidatos, divisÃ£o temporal e verificaÃ§Ãµes de vazamento.
- `ml/models/demand_model.json`: versÃ£o, fingerprint, parÃ¢metros, ambiente, mÃ©tricas e metadados do modelo.
- `ml/data/relatorio_qualidade.json`: balanÃ§o e estatÃ­sticas da limpeza.
- `ml/tests/`: testes automatizados do mÃ³dulo de Machine Learning.

