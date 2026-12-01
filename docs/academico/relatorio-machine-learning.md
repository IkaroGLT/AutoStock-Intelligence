# Relatório Experimental — Machine Learning no AutoStock Intelligence

**Projeto:** AutoStock Intelligence  
**Issue relacionada:** AS-11 (documentação); desenvolvimento técnico nas AS-07/AS-08  
**Atualização:** 01/12/2026  
**Status:** estrutura de relatório; resultados experimentais completos dependem do responsável pelo módulo ML.

## 1. Objetivo

Documentar a investigação de métodos de previsão de demanda e sua possível utilização como apoio ao planejamento de reposição. O relatório deve distinguir dados sintéticos de dados reais e não apresentar métricas não verificadas.

## 2. Responsabilidade e escopo

O módulo `ml/` possui desenvolvimento próprio e é mantido por outro integrante da equipe. Esta documentação não altera código de preparação, treinamento, avaliação, modelos ou inferência. Os resultados técnicos finais devem ser fornecidos e revisados pelo responsável pelo módulo.

## 3. Dados

A documentação final deve informar:
- fonte e autorização de uso;
- natureza real ou sintética;
- período coberto;
- quantidade de registros e produtos;
- granularidade temporal;
- tratamento de ausências, duplicidades e valores extremos;
- distinção entre vendas, ajustes, perdas e outras saídas;
- limitações de representatividade.

**Evidência atualmente compartilhada:** há dados sintéticos utilizados em experimentos locais. Arquivos de dados e artefatos locais ignorados pelo Git não estão automaticamente disponíveis em runners do GitHub Actions.

## 4. Preparação e metodologia

O responsável pelo módulo deve descrever:
1. limpeza e transformação;
2. agregação temporal;
3. engenharia de atributos;
4. separação temporal de treino e teste;
5. baseline;
6. algoritmos avaliados;
7. estratégia de validação;
8. prevenção de vazamento de dados.

Não preencher parâmetros ou resultados sem relatório experimental correspondente.

## 5. Exemplo de inferência local

Foi compartilhado um resultado experimental local identificado como `demand-v1-fd6bc337`, para `SKU-001`, com horizonte de sete dias e total previsto de 9,13 unidades, utilizando dados sintéticos.

Esse resultado é apenas uma demonstração de execução. Não é métrica de acurácia, não comprova generalização, não valida desempenho em dados reais e não deve ser utilizado como recomendação operacional sem avaliação adicional.

## 6. Métricas que devem ser apresentadas

O relatório final deve incluir, quando aplicáveis:
- MAE;
- RMSE;
- MAPE ou sMAPE, com tratamento explícito de valores zero;
- comparação com baseline;
- resultados por produto ou grupo;
- período de treino e teste;
- intervalo de previsão e horizonte;
- análise de resíduos e limitações.

Nenhuma dessas métricas é declarada neste documento porque não foi fornecida evidência consolidada nesta atualização.

## 7. Integração com a API

A integração deve documentar:
- contrato de entrada e saída;
- validação de SKU/horizonte;
- comportamento quando modelo ou dados não existem;
- timeout e tratamento de falhas;
- versão do modelo;
- reprodução da inferência;
- proteção para não bloquear operações transacionais de estoque.

A presença de código em `app.previsoes` não comprova, por si só, disponibilidade de artefatos em todos os ambientes.

## 8. Reprodutibilidade

Para tornar o experimento reproduzível, registrar dependências, versão do Python, comando de preparação/treino, configuração, sementes aleatórias quando aplicáveis, localização dos dados, hash/versão do dataset e do artefato. Não versionar dados sensíveis ou artefatos sem autorização do responsável.

## 9. Limitações

- Dados sintéticos não representam necessariamente o comportamento real de vendas.
- Saídas de estoque podem incluir perdas, ajustes e transferências, não apenas vendas.
- Séries curtas ou incompletas limitam a confiabilidade.
- Uma previsão é estimativa e não garantia de disponibilidade.
- O resultado local citado não permite inferir acurácia.

## 10. Conclusão provisória

O projeto possui uma linha experimental de previsão e uma integração técnica em evolução. A conclusão acadêmica sobre desempenho do modelo depende do relatório do responsável por ML, com dados, metodologia, baseline, métricas e limitações efetivamente verificadas.

## 11. Campos obrigatórios para a versão final

| Item | Informação a preencher pelo responsável ML |
|---|---|
| Dataset e origem | Pendente |
| Natureza (real/sintético) | Dados sintéticos usados em experimento local; confirmar conjunto final |
| Período e registros | Pendente |
| Baseline | Pendente |
| Algoritmos avaliados | Pendente |
| Separação temporal | Pendente |
| MAE/RMSE/MAPE ou métrica escolhida | Pendente |
| Modelo selecionado e justificativa | Pendente |
| Artefato reproduzível | Pendente |
| Limitações e ameaças à validade | Pendente |
