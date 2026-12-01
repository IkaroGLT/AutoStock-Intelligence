# Relatório — Engenharia de Requisitos e Validação do AutoStock Intelligence

**Projeto:** AutoStock Intelligence  
**Issue:** AS-11  
**Data:** 01/12/2026  
**Status:** minuta acadêmica para revisão da equipe e adequação ao modelo exigido pela disciplina.

## 1. Introdução

O AutoStock Intelligence é uma aplicação web acadêmica proposta para apoiar o controle de estoque por meio de cadastro de produtos, movimentações, histórico, importações, integrações e indicadores. O projeto também investiga o uso de Machine Learning para apoiar estimativas de demanda.

## 2. Problema e justificativa

O problema investigado envolve divergências entre registros e quantidades físicas, erros de contagem/cadastro/movimentação, conferências frequentes e dificuldade de identificar necessidades de reposição.

O questionário aplicado entre 13 e 17/11/2026 recebeu cinco registros. Quatro respostas consentidas foram analisadas e uma resposta sem consentimento foi excluída. Todos os quatro participantes considerados relataram conferência física diária. Os resultados são exploratórios e não representam estatisticamente o mercado.

## 3. Técnicas de elicitação

Foram documentadas duas técnicas:
1. **Análise documental:** leitura de documentação, esquemas, rotas e testes de sistemas de referência para identificar regras, entidades e lacunas.
2. **Questionário:** levantamento de rotinas, dificuldades, conferências, correções, alertas e interesse em análise histórica com pessoas com experiência prática.

Os achados sustentam requisitos de rastreabilidade, integridade, monitoramento e reposição, mas não comprovam eficácia da solução.

## 4. Requisitos

O catálogo contempla 13 requisitos funcionais (RF-01 a RF-13), incluindo autenticação, autorização, produtos, entradas, saídas, histórico, importação, webhooks, alertas, dashboard, previsão e correção auditável.

Foram definidos cinco requisitos não funcionais com critérios mensuráveis: desempenho, segurança, confiabilidade, cobertura dos serviços centrais e usabilidade. As metas permanecem critérios de avaliação e não devem ser apresentadas como atendidas sem evidência.

A priorização utiliza MoSCoW e está registrada em `docs/requisitos.md`.

## 5. Histórias de usuário e rastreabilidade

Foram documentadas histórias com cenários Gherkin para autenticação, permissões, produtos, movimentações, histórico, importação, webhooks, alertas, dashboard, previsão e correção RF-13. A matriz de rastreabilidade relaciona requisitos, Issues, componentes e testes.

## 6. Arquitetura e implementação

A arquitetura separa frontend React/TypeScript, backend FastAPI, persistência SQLite e módulo de ML. O backend possui módulos de autenticação, produtos, estoque, importações, webhooks e alertas. A integração frontend/API está em evolução e deve ser descrita conforme o código efetivamente integrado.

## 7. Testes e qualidade

A execução local registrada em 30/11/2026 apresentou 161 testes backend aprovados, 29 avisos e 80% de cobertura global do pacote `app`. O valor global não comprova automaticamente 70% nos serviços centrais; o escopo precisa ser formalizado.

A execução de GitHub Actions analisada em 01/12/2026 falhou no Ruff antes de iniciar os testes backend. A etapa de segurança registrou `pip-audit` sem vulnerabilidades conhecidas e passou no bloqueio Bandit de alta severidade, mas a geração do relatório encontrou achados de baixa/média severidade. Portanto, não há evidência de pipeline integral aprovado nessa execução.

Não foram apresentados resultados formais de E2E, desempenho ou usabilidade nesta atualização.

## 8. Limitações

A pesquisa é pequena e exploratória. A previsão ML depende de dados adequados e avaliação temporal. Experimentos com dados sintéticos não comprovam acurácia em dados reais. O sistema não elimina inventários físicos nem substitui decisões humanas. A integração frontend/API ainda precisa de validação de todos os fluxos.

## 9. Conclusão

A elicitação documentada fundamenta a relevância do problema e orienta os requisitos do AutoStock Intelligence. Há evidências de evolução técnica e testes backend, mas a documentação distingue resultados locais, código em desenvolvimento e validações pendentes. A conclusão da AS-11 depende da revisão acadêmica, evidências completas de CI, avaliação não funcional e relatório experimental de ML.

## 10. Documentos de apoio

- `docs/academico/contextualizacao.md`
- `docs/academico/elicitacao-requisitos.md`
- `docs/academico/validacao-as11.md`
- `docs/academico/historias-bdd.md`
- `docs/academico/matriz-rastreabilidade.md`
- `docs/academico/estrategia-testes.md`
- `docs/academico/qualidade-iso25010.md`
- `docs/requisitos.md`
- `docs/arquitetura.md`

> Antes da entrega, conferir o limite de oito páginas, o modelo da disciplina, as referências bibliográficas exigidas e a identificação dos integrantes. Esta minuta não substitui a revisão docente.
