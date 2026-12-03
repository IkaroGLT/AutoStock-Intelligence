# AutoStock Intelligence — Machine Learning

## Objetivo

Desenvolver, avaliar e disponibilizar modelos de previsão de demanda para apoiar o planejamento de estoque e a tomada de decisão sobre reposição.

O módulo ML é mantido separadamente das operações transacionais do backend FastAPI. A integração disponibiliza previsões à aplicação, sem executar compras ou movimentações de estoque automaticamente.

## Organização

- `data/`: conjuntos de dados e relatórios locais de qualidade.
- `preprocessing/`: geração, limpeza, transformação e agregação dos dados.
- `training/`: baselines, treinamento, avaliação e geração de relatórios.
- `inference/`: carregamento do modelo e execução de previsões.
- `models/`: metadados e artefatos do modelo treinado.
- `tests/`: testes de preparação, atributos, avaliação, treinamento e inferência.

## Estado atual

- **AS-02:** estrutura inicial do módulo preparada.
- **AS-07:** preparação do dataset sintético, limpeza, engenharia de atributos, baselines e avaliação temporal implementadas.
- **AS-08:** algoritmos candidatos avaliados; modelo `hist_gradient_boosting` treinado, registrado e integrado ao fluxo de previsão da aplicação.

Modelo registrado:

- Algoritmo: `hist_gradient_boosting`.
- Versão: `demand-v1-fd6bc337`.
- Horizonte avaliado: 7 dias.
- Natureza dos dados: sintética.
- Produtos: 20.
- Registros de demanda diária: 14.596.
- Período: 2024-12-01 a 2026-11-30.

No conjunto de teste, o modelo obteve WAPE de 25,6%, contra 30,3% do baseline de média móvel de 28 dias. O resultado é experimental e restrito aos dados sintéticos utilizados; não comprova desempenho equivalente com vendas reais.

Consulte `docs/ml-avaliacao.md` para os resultados e detalhes metodológicos.

## Reprodutibilidade

A partir da raiz do repositório, os comandos principais são:

```bash
py -m ml.preprocessing.build_dataset
py -m ml.training.train --report docs/ml-avaliacao.md
```

A geração e o treinamento utilizam a semente 42. A versão, o fingerprint dos dados, a divisão temporal, os parâmetros e as métricas são registrados nos metadados do modelo em `ml/models/demand_model.json`.

Para executar os testes do módulo, utilize o ambiente Python configurado para o projeto e execute:

```bash
py -m pytest ml/tests -v
```

## Limitações conhecidas

- O conjunto utilizado é sintético e não representa vendas reais.
- Dias sem venda são preenchidos com demanda zero; rupturas de estoque podem fazer a demanda observada subestimar a demanda verdadeira.
- Não são consideradas variáveis externas como preço, promoções, feriados ou clima.
- A previsão é recursiva e a incerteza pode aumentar com o horizonte.
- A previsão é uma estimativa para apoio à decisão, não uma garantia de venda ou disponibilidade de estoque.
