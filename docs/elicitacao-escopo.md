# AutoStock Intelligence — Plano de elicitação e escopo

**Origem:** AS-01  
**Atualização:** AS-11 — 01/12/2026

## 1. Problema investigado

Pessoas responsáveis por estoque podem enfrentar divergências entre saldo registrado e quantidade física, erros de lançamento, necessidade de conferência recorrente e dificuldade para identificar reposição. O projeto investiga uma solução web que centralize registros, rastreie movimentações e apresente indicadores.

A solução não elimina inventários físicos nem substitui a decisão humana.

## 2. Técnica A — Análise documental

**Objetivo:** compreender processos existentes, estruturas, regras e lacunas técnicas.

O plano da AS-01 registrou análise de documentação e código de projetos de referência, incluindo README, arquitetura, esquema SQL, rotas e testes. Essa técnica fundamentou requisitos de cadastro, saldo, movimentações, integração, idempotência e auditoria.

**Limite da evidência:** o documento registra a análise realizada pela equipe, mas não representa uma auditoria independente de todos os sistemas de referência. A equipe deve manter os materiais de origem e registrar revisões relevantes.

## 3. Técnica B — Questionário

**Objetivo:** identificar dificuldades relatadas por pessoas com experiência prática em controle de estoque.

**Período de aplicação:** 13 a 17/11/2026.  
**Registros recebidos:** 5.  
**Respostas consideradas:** 4 com consentimento.  
**Exclusão:** 1 registro sem consentimento.  
**Amostra:** exploratória, não probabilística e não representativa estatisticamente.

Entre as quatro respostas consentidas, todas relataram conferência física diária. Foram mencionados erros de contagem, divergências entre registros e quantidades físicas, dificuldades com cadastro/organização de produtos e necessidade de acompanhar estoque mínimo e reposição.

O relatório analítico está em [`academico/validacao-as11.md`](academico/validacao-as11.md).

## 4. Escopo do MVP

**Incluído no escopo:**
- Autenticação e autorização.
- Cadastro, consulta e atualização de produtos.
- Entradas, saídas e histórico.
- Correções auditáveis conforme RF-13.
- Importação CSV/XLSX.
- Webhooks autenticados e idempotentes.
- Alertas e indicadores.
- Investigação experimental de previsão de demanda.
- Testes, CI e documentação.

**Fora do escopo inicial:**
- ERP de terceiros em produção.
- Pagamentos.
- Aplicativo móvel nativo.
- Múltiplos depósitos com transferência automatizada.
- Operação offline complexa.
- Reconciliação totalmente autônoma.
- Garantia de precisão de previsão sem histórico suficiente.

## 5. Decisões derivadas

A pesquisa sustenta a relevância de centralização, rastreabilidade, conferência orientada por exceções e monitoramento de estoque mínimo. Não comprova eficácia do AutoStock, redução percentual de tempo, precisão de previsão ou eliminação de inventários.

## 6. Aprovação e manutenção

A equipe deve registrar formalmente a aprovação do escopo, responsável e data. Alterações devem ser refletidas em `docs/requisitos.md`, histórias BDD e matriz de rastreabilidade.
