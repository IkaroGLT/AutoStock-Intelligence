# AutoStock Intelligence — Contextualização do Projeto

**Issue:** AS-11 — Documentação Técnica e Acadêmica  
**Versão:** 0.3 — consolidação de elicitação e estado técnico  
**Data:** 01/12/2026

## 1. Introdução

O gerenciamento de estoque exige acompanhamento de entradas, saídas, quantidades disponíveis e necessidades de reposição. Registros inconsistentes, informações distribuídas e dependência de conferências físicas frequentes podem dificultar a identificação de divergências e a tomada de decisão.

O AutoStock Intelligence propõe uma aplicação web para centralizar operações de estoque, manter histórico de movimentações, automatizar importações e integrações, identificar exceções e investigar o uso de análise de dados para apoiar a previsão de demanda.

## 2. Problema identificado e validação exploratória

O problema investigado envolve divergências entre estoque físico e registrado, erros de contagem/cadastro/movimentação, esforço de conferência e dificuldade de acompanhar reposição.

Foi aplicado um questionário entre 13 e 17 de novembro de 2026. Foram recebidos cinco registros; quatro apresentaram consentimento e foram considerados na análise. Um registro sem consentimento foi excluído.

Todos os quatro participantes considerados relataram realizar conferências físicas diariamente. Também foram citadas divergências entre registros e estoque físico, erros em saídas e cadastros, organização de produtos e tamanhos, e necessidade de contagens adicionais para corrigir diferenças. Os participantes mencionaram ferramentas e processos variados, incluindo planilhas e sistemas informatizados.

A amostra é pequena, exploratória e não probabilística. Os resultados não podem ser generalizados para todas as empresas. A análise completa está em [`validacao-as11.md`](validacao-as11.md).

## 3. Questão norteadora

Como desenvolver uma aplicação web que centralize informações de estoque, preserve a rastreabilidade das movimentações e apresente indicadores que facilitem o acompanhamento operacional e apoiem decisões de reposição, sem eliminar a necessidade de conferência física e validação humana?

## 4. Objetivo geral

Desenvolver uma aplicação web de gerenciamento de estoque que integre cadastro de produtos, movimentações, automação operacional, rastreabilidade, monitoramento por indicadores e recursos experimentais de análise de dados.

## 5. Objetivos específicos

- Autenticar usuários e controlar permissões.
- Cadastrar, consultar e atualizar produtos.
- Registrar entradas e saídas com integridade de saldo.
- Preservar histórico auditável.
- Disponibilizar correções autorizadas de lançamentos.
- Importar arquivos CSV e XLSX.
- Processar webhooks autenticados e idempotentes.
- Identificar produtos em estoque mínimo e exceções.
- Apresentar indicadores operacionais.
- Investigar modelos de previsão de demanda com limitações explícitas.
- Aplicar engenharia de requisitos, testes e avaliação de qualidade.

## 6. Justificativa

As respostas do questionário reforçam que conferências físicas e divergências de registro aparecem em contextos distintos, inclusive onde são utilizados sistemas informatizados. Isso sustenta a necessidade de rastreabilidade, consistência e indicadores para direcionar a atenção às exceções.

A proposta busca organizar registros e facilitar o acompanhamento, não substituir inventários físicos. A frequência de conferência deve considerar o risco e a realidade de cada operação.

## 7. Público-alvo

Microempreendedores e empresas de pequeno e médio porte que necessitam acompanhar produtos, movimentações e reposição. Os perfis de uso previstos são Administrador e Operador. Integrações externas são tratadas como clientes não humanos autenticados separadamente.

## 8. Solução e escopo

A solução utiliza frontend web, API backend e banco SQLite. Os módulos contemplam autenticação, produtos, estoque, importações, webhooks, alertas, dashboard e investigação de previsão de demanda.

A implementação evolui por Issues. A descrição de uma funcionalidade no escopo não comprova sua conclusão ou homologação. O estado conhecido está no README e na matriz de rastreabilidade.

## 9. Benefícios esperados

- Centralização de informações.
- Maior rastreabilidade das movimentações.
- Identificação mais acessível de divergências e exceções.
- Acompanhamento de produtos que precisam de reposição.
- Redução de tarefas repetitivas por importação e integração.
- Disponibilização de indicadores para apoiar decisões.

Esses benefícios são objetivos. Ganhos de tempo, precisão ou eficiência precisam ser medidos antes de serem apresentados como resultados.

## 10. Limitações

- A pesquisa possui quatro respostas consentidas e não representa estatisticamente o mercado.
- A qualidade dos indicadores depende da qualidade dos registros.
- O sistema não elimina inventários ou auditorias físicas.
- A previsão de demanda depende de dados históricos representativos.
- Resultados experimentais com dados sintéticos não demonstram desempenho em dados reais.
- O estado de integração de cada tela deve ser confirmado na branch efetivamente integrada.

## 11. Estado técnico conhecido

O backend possui módulos de autenticação, produtos, estoque, importações, webhooks e alertas. A integração do frontend com a API está em andamento. A execução local registrada da suíte backend apresentou 161 testes aprovados, 29 avisos e 80% de cobertura global. A execução do GitHub Actions analisada em 01/12/2026 falhou antes da etapa de testes por uma regra Ruff E402 no serviço de integração de previsões.

Essas evidências não comprovam E2E, usabilidade, desempenho ou conclusão de todas as telas.

## 12. Referências internas

- [`../requisitos.md`](../requisitos.md)
- [`../arquitetura.md`](../arquitetura.md)
- [`../elicitacao-escopo.md`](../elicitacao-escopo.md)
- [`elicitacao-requisitos.md`](elicitacao-requisitos.md)
- [`validacao-as11.md`](validacao-as11.md)
- [`historias-bdd.md`](historias-bdd.md)
- [`matriz-rastreabilidade.md`](matriz-rastreabilidade.md)
- [`estrategia-testes.md`](estrategia-testes.md)
- [`qualidade-iso25010.md`](qualidade-iso25010.md)
- [Issue AS-11](https://github.com/IkaroGLT/AutoStock-Intelligence/issues/11)
