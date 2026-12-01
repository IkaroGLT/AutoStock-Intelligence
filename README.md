# AutoStock Intelligence

Sistema web acadêmico para gestão e monitoramento de estoque, com API, interface web, automação operacional e investigação de técnicas de previsão de demanda.

> **Estado da documentação:** atualização proposta para a AS-11 em 01/12/2026. Os estados descritos distinguem implementação local, código versionado, testes executados e atividades ainda pendentes. A existência de uma funcionalidade documentada não significa homologação em produção.

## 1. Objetivo

O AutoStock Intelligence busca centralizar cadastro de produtos, movimentações, histórico, importações e eventos externos, oferecendo indicadores para apoiar o acompanhamento do estoque. O módulo de Machine Learning é experimental e investiga a previsão de demanda a partir de dados históricos.

O sistema não elimina a necessidade de inventários físicos, conferências periódicas ou validação humana.

## 2. Estado conhecido do projeto

| Área                           | Estado documentado em 01/12/2026                                                                                                                                                                                                                                                                                             |
| ------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Backend FastAPI                | Autenticação, autorização, produtos, estoque, importações, webhooks e alertas implementados em diferentes Issues.                                                                                                                                                                                                            |
| Banco SQLite                   | Persistência e banco isolado para testes automatizados.                                                                                                                                                                                                                                                                      |
| Autenticação                   | JWT, hash de senha, usuários ativos/inativos e permissões por papel. Primeiro administrador de teste criado em ambiente local.                                                                                                                                                                                               |
| Frontend React                 | Interface em evolução; integração real com API em andamento na branch de desenvolvimento AS-05.                                                                                                                                                                                                                              |
| Produtos e movimentações       | Serviços de integração frontend/API existentes na branch de trabalho; validar o estado final após revisão e merge.                                                                                                                                                                                                           |
| Gestão de usuários no frontend | Ainda pendente de integração completa na última revisão compartilhada.                                                                                                                                                                                                                                                       |
| Machine Learning               | Módulo separado, sob responsabilidade de outro integrante. Há código de preparação/inferência e experimentos locais com dados sintéticos; artefatos locais ignorados pelo Git não são reproduzíveis automaticamente no CI.                                                                                                   |
| Testes backend                 | Execução local registrada: 161 testes aprovados, 29 avisos e cobertura global de 80% em `app`.                                                                                                                                                                                                                               |
| Cobertura central              | A cobertura global não deve ser apresentada como prova automática de 70% em cada serviço central; o escopo precisa ser explicitado e validado.                                                                                                                                                                               |
| GitHub Actions                 | Workflow criado na branch AS-10. A execução 46639696233 falhou antes da etapa de testes por E402 no serviço de integração de ML. As verificações de dependências e bloqueio de achados Bandit de alta severidade passaram; a geração do relatório Bandit produziu anotação tolerada. Correções do workflow estão em revisão. |
| E2E, usabilidade e desempenho  | Não há evidência suficiente nesta atualização para declarar esses critérios concluídos.                                                                                                                                                                                                                                      |

Os estados acima são um retrato das evidências compartilhadas pela equipe, não uma certificação de release ou de produção.

## 3. Tecnologias

- **Frontend:** React, TypeScript e Vite.
- **Backend:** Python e FastAPI.
- **Persistência:** SQLite.
- **Autenticação:** JWT e Argon2.
- **Testes backend:** Pytest e pytest-cov.
- **Qualidade estática/CI:** Ruff, ESLint, TypeScript, Vite, pip-audit e Bandit.
- **Machine Learning:** Python e bibliotecas de análise/modelagem mantidas no módulo `ml/`.

## 4. Estrutura principal

```text
AutoStock-Intelligence/
├── backend/
│   ├── app/
│   │   ├── auth/
│   │   ├── products/
│   │   ├── stock/
│   │   ├── imports/
│   │   ├── webhooks/
│   │   ├── alerts/
│   │   ├── previsoes/
│   │   └── db/
│   └── tests/
├── frontend/
│   └── src/
│       ├── components/
│       ├── pages/
│       └── services/
├── ml/
│   ├── data/
│   ├── preprocessing/
│   ├── training/
│   ├── inference/
│   └── tests/
├── docs/
│   └── academico/
└── .github/workflows/
```

A árvore é resumida. Consulte o repositório para a estrutura integral e atualizada.

## 5. Configuração local

### 5.1. Backend — PowerShell

Na raiz do repositório:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Configure os segredos no terminal atual. Gere valores próprios; não reutilize os exemplos:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
$env:AUTOSTOCK_JWT_SECRET = "COLE_A_CHAVE_GERADA"
$env:AUTOSTOCK_WEBHOOK_TOKEN = "COLE_OUTRO_SEGREDO_INDEPENDENTE"
```

Opcionalmente, defina o caminho do banco:

```powershell
$env:AUTOSTOCK_DB_PATH = "data"
```

Inicialize o banco:

```powershell
python -m app.db.init_db
```

Crie o primeiro administrador, se o banco ainda não possuir usuários:

```powershell
python -m app.auth.bootstrap_admin
```

Inicie a API:

```powershell
uvicorn app.main:app --reload
```

Documentação interativa: `http://127.0.0.1:8000/docs`.

### 5.2. Frontend — PowerShell

Em outro terminal, na raiz:

```powershell
cd frontend
npm ci
npm run dev
```

Verificações:

```powershell
npm run lint
npm run build
```

A integração frontend/API deve ser configurada conforme as variáveis e instruções presentes na versão atual do frontend. Não presuma que dados demonstrativos e dados da API estejam sincronizados em todas as telas.

## 6. Testes

### Backend

```powershell
cd backend
python -m pytest tests -v
```

Cobertura:

```powershell
python -m pytest tests --cov=app --cov-report=term-missing --cov-report=xml:coverage.xml
```

O relatório `coverage.xml` é artefato gerado; não deve ser versionado salvo decisão explícita do projeto.

### Frontend

```powershell
cd frontend
npm run lint
npm run build
```

A execução local registrada em 30/11/2026 apresentou 161 testes backend aprovados, 29 avisos e cobertura global de 80% para o pacote `app`. Esse resultado não comprova testes E2E nem desempenho, e não deve ser confundido com uma execução bem-sucedida do GitHub Actions.

## 7. Segurança

- Configure `AUTOSTOCK_JWT_SECRET` e `AUTOSTOCK_WEBHOOK_TOKEN` com valores fortes e independentes.
- Nunca versione `.env`, tokens, senhas, bancos de dados pessoais ou credenciais.
- O acesso a operações protegidas deve ser validado no backend.
- O token de webhook é independente do JWT de usuários.
- A auditoria de dependências e a análise estática não substituem testes de autorização, validação de entrada e revisão de lógica.

## 8. Documentação

| Documento                                                                                                | Conteúdo                                                             |
| -------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------- |
| [`docs/arquitetura.md`](docs/arquitetura.md)                                                             | Arquitetura lógica e estado de implementação.                        |
| [`docs/requisitos.md`](docs/requisitos.md)                                                               | Requisitos funcionais, não funcionais e MoSCoW.                      |
| [`docs/elicitacao-escopo.md`](docs/elicitacao-escopo.md)                                                 | Técnicas de elicitação e escopo.                                     |
| [`docs/academico/contextualizacao.md`](docs/academico/contextualizacao.md)                               | Problema, objetivos, justificativa e limites.                        |
| [`docs/academico/elicitacao-requisitos.md`](docs/academico/elicitacao-requisitos.md)                     | Método, amostra e requisitos derivados.                              |
| [`docs/academico/validacao-as11.md`](docs/academico/validacao-as11.md)                                   | Análise das respostas do questionário.                               |
| [`docs/academico/historias-bdd.md`](docs/academico/historias-bdd.md)                                     | Histórias e cenários Gherkin.                                        |
| [`docs/academico/matriz-rastreabilidade.md`](docs/academico/matriz-rastreabilidade.md)                   | Relação entre requisitos, Issues, componentes e testes.              |
| [`docs/academico/estrategia-testes.md`](docs/academico/estrategia-testes.md)                             | Estratégia e evidências de testes.                                   |
| [`docs/academico/qualidade-iso25010.md`](docs/academico/qualidade-iso25010.md)                           | Avaliação baseada em características da ISO/IEC 25010.               |
| [`docs/academico/relatorio-engenharia-requisitos.md`](docs/academico/relatorio-engenharia-requisitos.md) | Minuta de relatório acadêmico de Engenharia de Requisitos.           |
| [`docs/academico/relatorio-machine-learning.md`](docs/academico/relatorio-machine-learning.md)           | Estrutura do relatório experimental de ML, com lacunas explicitadas. |

O módulo `ml/` possui documentação e responsabilidade próprias. Esta atualização não altera `ml/README.md` nem arquivos de implementação, treinamento ou avaliação pertencentes ao responsável por ML.

## 9. Limitações conhecidas

- A amostra de elicitação é pequena e exploratória.
- Não há base para generalizar os resultados do questionário para todas as empresas.
- A cobertura global não substitui a análise por serviço central.
- O pipeline AS-10 ainda precisa de uma execução integral aprovada.
- E2E, usabilidade e desempenho precisam de evidências específicas.
- Resultados locais de ML com dados sintéticos não demonstram desempenho em dados reais.
- Artefatos locais ignorados pelo Git podem impedir a reprodução de inferências no CI.

## 9.1 Limitações e atividades pendentes da AS-10

Embora a implementação inicial do pipeline de integração contínua tenha sido realizada, a AS-10 permanece parcialmente concluída.

As validações registraram 161 testes automatizados aprovados e cobertura global de 80%. Entretanto, esse percentual não representa uma distribuição uniforme entre os módulos, sendo necessária a ampliação dos testes em componentes com menor cobertura, especialmente autenticação e previsões.

A análise de segurança com Bandit também foi integrada, mas seus apontamentos de baixa e média severidade ainda precisam ser avaliados e tratados.

Além disso, permanece pendente a validação dos testes estruturais do módulo de Machine Learning no ambiente de CI, em alinhamento com o responsável por esse componente.

Por fim, é necessário confirmar a execução integral do pipeline sem falhas e revisar os avisos de depreciação das GitHub Actions utilizadas.

**Status da AS-10: parcialmente concluída.** A implementação inicial foi realizada, mas as atividades pendentes devem ser resolvidas antes de considerar a entrega integralmente validada.

## 10. Versionamento

O desenvolvimento utiliza branches por atividade e Pull Requests para revisão. A documentação deve ser atualizada quando uma funcionalidade for implementada, testada ou alterada. Toda afirmação de conclusão deve apontar para uma Issue, PR, execução de teste ou relatório verificável.

---

**AutoStock Intelligence — documentação técnica e acadêmica.**
