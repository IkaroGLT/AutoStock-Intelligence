# Machine Learning — AutoStock Intelligence (AS-07 e AS-08)

Previsão de demanda diária por produto, com horizonte inicial de 7 dias.

## Instalação (PowerShell, na raiz do repositório)

```powershell
cd backend
.\.venv\Scripts\python.exe -m pip install -r ..\ml\requirements.txt
cd ..
```

## Uso (sempre a partir da raiz do repositório)

```powershell
# 1) AS-07: gerar/limpar o dataset (dados SINTÉTICOS por padrão)
backend\.venv\Scripts\python.exe -m ml.preprocessing.build_dataset

# 2) AS-07/AS-08: treinar, avaliar contra o baseline e salvar o modelo + relatório
backend\.venv\Scripts\python.exe -m ml.training.train --report docs/ml-avaliacao.md

# 3) Testes do módulo
backend\.venv\Scripts\python.exe -m unittest discover -s ml/tests -t .
```

Para usar movimentações reais: `-m ml.preprocessing.build_dataset --raw caminho.csv`
(colunas obrigatórias: `sku, tipo, quantidade, data`; opcionais: `movimentacao_id, status, categoria`)
e depois `-m ml.training.train --nature real`.

## Estrutura

| Pasta | Conteúdo |
|---|---|
| `preprocessing/` | gerador sintético, limpeza, agregação diária, atributos, divisão temporal |
| `training/` | métricas, baselines, avaliação por janelas de 7 dias, treino e seleção |
| `inference/` | previsão recursiva, serviço de inferência, avaliação de reposição |
| `data/`, `models/` | arquivos gerados (não versionar; ver `.gitignore`) |
| `tests/` | testes automatizados |

Documentação: `docs/ml-dataset.md` (AS-07), `docs/ml-modelo.md` (AS-08) e `docs/ml-avaliacao.md` (resultados).

> Segurança: o modelo é um arquivo `joblib` (pickle). Carregue apenas arquivos gerados por você/pela equipe.
