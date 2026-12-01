# AutoStock Intelligence — Arquitetura e estado de implementação

**Documento relacionado:** AS-11  
**Atualização:** 01/12/2026  
**Status:** descrição da arquitetura e do estado conhecido; detalhes de cada módulo devem ser confirmados no código da branch integrada.

## 1. Objetivo

Descrever a separação de responsabilidades entre frontend, API, persistência, integrações e módulo de Machine Learning, distinguindo arquitetura implementada de funcionalidades em evolução.

## 2. Visão lógica

```mermaid
flowchart TB
  U[Usuário] --> FE[Frontend React + TypeScript]
  FE <-->|HTTP / JSON| API[API FastAPI]
  API --> AUTH[Autenticação e permissões]
  API --> PROD[Produtos]
  API --> STOCK[Movimentações e correções]
  API --> IMP[Importações]
  API --> WH[Webhooks]
  API --> ALERT[Alertas]
  API --> DB[(SQLite)]
  API --> ML[Serviço de inferência]
  ML --> MODEL[Artefatos de modelo e dados]
  CI[GitHub Actions] -.-> FE
  CI -.-> API
  CI -.-> TEST[Testes e auditorias]
```

O frontend não deve acessar SQLite diretamente. Regras transacionais e validações de autorização pertencem ao backend. O módulo ML deve permanecer separado das operações transacionais de estoque.

## 3. Camadas e responsabilidades

| Camada | Tecnologia | Responsabilidade |
|---|---|---|
| Interface | React, TypeScript, Vite | Apresentação, interação e chamadas aos serviços frontend. |
| API | FastAPI, Pydantic | Contratos HTTP, validação de entrada, autenticação e autorização. |
| Serviços de negócio | Python | Regras de produtos, estoque, importação, alertas e integrações. |
| Persistência | SQLite | Dados transacionais, usuários, produtos, movimentações e eventos. |
| ML | Python | Preparação de dados, treinamento, avaliação e inferência, conforme o escopo do responsável pelo módulo. |
| Qualidade | Pytest, Ruff, ESLint, TypeScript, GitHub Actions | Verificação automatizada e geração de evidências. |

## 4. Módulos do backend

- `app.auth`: login, usuários, tokens e permissões.
- `app.products`: cadastro, consulta e atualização de produtos.
- `app.stock`: movimentações, saldo e histórico.
- `app.imports`: processamento de arquivos CSV/XLSX.
- `app.webhooks`: autenticação e processamento idempotente de eventos.
- `app.alerts`: estoque baixo e resumo de exceções.
- `app.previsoes`: integração com a camada de inferência; depende dos contratos e artefatos do módulo ML.
- `app.db`: configuração, conexão e inicialização do banco.

## 5. Integração frontend/API

A integração está em evolução na branch de trabalho `feature/as05-integracao-api`. Foram compartilhados serviços frontend para comunicação HTTP, armazenamento de sessão/autenticação, produtos e movimentações. A integração de gerenciamento de usuários no frontend ainda estava pendente na última revisão conhecida.

A descrição acima não significa que toda tela esteja integrada. A validação final deve comparar cada tela com os serviços chamados e confirmar se não há persistência demonstrativa paralela.

## 6. Autenticação e segurança

A API utiliza JWT para autenticação de usuários, hash de senha e autorização por papéis/permissões. O segredo JWT é fornecido por `AUTOSTOCK_JWT_SECRET`. Webhooks utilizam segredo próprio, `AUTOSTOCK_WEBHOOK_TOKEN`, independente do JWT.

A autorização deve ser executada no backend; ocultar botões no frontend não constitui controle de acesso.

## 7. Persistência e integridade

SQLite é utilizado no MVP. As operações que alteram saldo devem utilizar os serviços centrais e transações. Importações e webhooks devem preservar integridade, tratar duplicidades e evitar gravações parciais.

O histórico deve permitir investigar movimentações. Correções de lançamentos devem preservar o registro original e criar evento compensatório, conforme o contrato RF-13 e sua implementação efetiva.

## 8. Machine Learning

O módulo ML é mantido separadamente e possui responsabilidade de desenvolvimento própria. A API pode consumir serviços de inferência, mas isso não comprova que o modelo esteja treinado, validado em dados reais ou disponível em todos os ambientes.

Há evidência de execução local de uma inferência experimental com dados sintéticos: horizonte de sete dias, SKU-001 e total previsto de 9,13 unidades, identificada por `demand-v1-fd6bc337`. Esse exemplo não é métrica de acurácia, não comprova generalização e não deve ser apresentado como previsão operacional validada. Arquivos de dados/modelos locais ignorados pelo Git não são automaticamente reproduzidos no CI.

## 9. CI e qualidade

O workflow da AS-10 executa verificações de backend, frontend, cobertura e segurança. A execução 46639696233 não concluiu o job backend porque o Ruff encontrou E402 no arquivo de integração de previsões. A etapa de testes não foi alcançada, razão pela qual o artefato de cobertura não foi produzido nessa execução.

A análise de dependências `pip-audit` e o bloqueio Bandit para achados de alta severidade passaram naquela execução. A geração do relatório Bandit retornou código diferente de zero por achados de baixa/média severidade, embora a etapa estivesse configurada para tolerar a falha. As correções de configuração devem ser validadas em nova execução.

## 10. Limitações e decisões pendentes

- Confirmar a integração final de cada tela frontend.
- Concluir gestão de usuários no frontend.
- Definir escopo de cobertura dos serviços centrais.
- Obter execução integral aprovada do workflow.
- Medir desempenho com ambiente, carga e resultados reproduzíveis.
- Executar fluxos E2E reais.
- Formalizar artefatos ML reproduzíveis e relatório experimental com métricas verificadas.
- Revisar e aprovar arquitetura e contratos com a equipe.

## 11. Referências

- [`requisitos.md`](requisitos.md)
- [`matriz-permissoes.md`](matriz-permissoes.md)
- [`contrato-rf13.md`](contrato-rf13.md)
- [`academico/estrategia-testes.md`](academico/estrategia-testes.md)
- [`academico/qualidade-iso25010.md`](academico/qualidade-iso25010.md)
