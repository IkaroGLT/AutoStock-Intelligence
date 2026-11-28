# AS-08 — Modelo de previsão de demanda, API e dashboard

## 1. Algoritmos comparados
Regressão Linear, Random Forest e HistGradientBoosting, todos sobre os mesmos atributos temporais e contra o
baseline da AS-07. Previsão **recursiva** (cada dia previsto alimenta o seguinte) com valores limitados a ≥ 0; a
mesma função é usada na avaliação e na API, então o desempenho medido é o entregue.

## 2. Treinamento e seleção
1. Treino, validação e teste cronológicos.
2. Candidatos treinados **só no treino**; escolha pelo menor WAPE na **validação** (janelas de 7 dias).
3. Modelo escolhido reajustado em treino+validação e medido no **teste** (nunca usado para escolher nada).
4. Registro de parâmetros, semente, divisão, métricas, ambiente e versão (`demand-v1-<hash dos dados>`).

Resultados completos: `docs/ml-avaliacao.md` (gerado por `py -m ml.training.train --report docs/ml-avaliacao.md`).

**Resumo (dados sintéticos):** HistGradientBoosting — WAPE diário 25,1% no teste contra 29,2% do baseline
(média móvel de 28 dias); MAE 2,34 contra 2,73. **No total acumulado de 7 dias o resultado é praticamente empate**
(10,2% contra 10,0%): o ganho está na previsão dia a dia, não no total semanal. Com dados reais os números mudarão.

## 3. Endpoint
`GET /previsoes/{produto_id}?dias=7` — autenticado. `dias` entre 1 e 14 (padrão 7; acima de 7 há aviso).
`GET /previsoes` lista os produtos com previsão disponível.

Resposta (200): `produto_id`, `horizonte_dias`, `previsoes[{data, quantidade_estimada}]`, `total_estimado`,
`versao_modelo`, `algoritmo`, `gerado_em`, `ultima_data_historico`, `dados_sinteticos`, `avisos`,
`historico` (últimos 30 dias), `reposicao`.

| Status | `codigo` | Quando |
|---|---|---|
| 401 | (da AS-03) | sem autenticação |
| 404 | `PRODUTO_NAO_ENCONTRADO` | produto inexistente |
| 422 | `HISTORICO_INSUFICIENTE` | menos de 28 dias de histórico ou menos de 5 dias com venda |
| 422 | (validação) | `dias` fora de 1–14 |
| 503 | `MODELO_INDISPONIVEL` | modelo não treinado/incompatível |
| 503 | `FONTE_DE_DADOS_INDISPONIVEL` | CSV/banco ausente ou com esquema incompatível |
| 500 | `FALHA_INFERENCIA` | erro na inferência (mensagem genérica, sem detalhes internos) |

Nunca são retornadas quantidades negativas.

## 4. Apoio à reposição
Compara estoque atual, demanda prevista no horizonte e estoque mínimo: `OK`, `ATENCAO` (projetado abaixo do mínimo),
`REPOR` (ruptura prevista) ou `INDISPONIVEL`. É apoio à decisão: **não há compra automática**. Limitações sempre
informadas: sem prazo de reposição do fornecedor e sem estoque de segurança.

## 5. Dashboard
`frontend/src/features/previsoes/`: histórico (30 dias) + previsão no mesmo gráfico (SVG, sem dependências novas),
total estimado, data de geração, versão do modelo, tabela diária, reposição e avisos. Previsões são rotuladas como
estimativas; dados sintéticos geram faixa de aviso; histórico insuficiente e indisponibilidade têm mensagens próprias.

## 6. Integração (passo a passo)
1. **Dependências:** acrescente o conteúdo de `ml/requirements.txt` a `backend/requirements.txt` (e `httpx`, se ainda
   não existir, para os testes HTTP).
2. **Treinar:** `py -m ml.preprocessing.build_dataset` e `py -m ml.training.train` (na raiz do repositório).
3. **Registrar o router** em `backend/app/main.py`:
   ```python
   from app.previsoes import create_router
   app.include_router(create_router(auth_dependency=<dependência de autenticação da AS-03>))
   ```
   Sem a AS-03, `create_router(allow_anonymous=True)` serve apenas para desenvolvimento local. Por padrão o
   router **recusa ser criado sem autenticação**.
4. **Fonte de dados:** padrão `AUTOSTOCK_FORECAST_SOURCE=csv` (dataset sintético). Para ler o SQLite
   (`AUTOSTOCK_FORECAST_SOURCE=sqlite`), **confira `SqliteMapping` em `backend/app/previsoes/providers.py`**:
   nomes de tabelas/colunas foram assumidos (a leitura do esquema real não foi possível) e devem ser ajustados.
5. **Frontend:** renderize `<PrevisoesPage api={{ getToken }} />` em uma rota/aba do dashboard, passando a função que
   devolve o token da sessão (padrão: `localStorage["autostock_token"]`). Defina `VITE_API_URL` se a API não estiver em
   `http://127.0.0.1:8000`. A API precisa liberar CORS para a origem do Vite (`http://localhost:5173`).
6. **Testes:** ver `ml/README.md`; backend: `python -m pytest -q` em `backend`.

## 7. Testes
- `ml/tests`: limpeza, atributos, vazamento, divisão, métricas, baselines, avaliação, treino reproduzível, serviço
  (formato, horizonte, histórico insuficiente, falha de inferência, não negativos, modelo ausente/corrompido), reposição.
- `backend/tests/test_previsoes_service.py`: provedores CSV/SQLite, contrato de resposta, produto inexistente.
- `backend/tests/test_previsoes_api.py`: endpoint HTTP (autenticação, formato, `dias`, 404, 422, 500, 503).
- `frontend/tests/previsoes.test.tsx` (opcional): API client, geometria do gráfico e renderização dos componentes.

## 8. Limitações
- Dados sintéticos: não há garantia de desempenho em dados reais.
- Previsão recursiva: o erro cresce com o horizonte; acima de 7 dias não foi avaliado.
- Sem variáveis externas (preço, promoção, feriados); demanda censurada por ruptura não tratada.
- A previsão é uma estimativa, não uma garantia de venda.
