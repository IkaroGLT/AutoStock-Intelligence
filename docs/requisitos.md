# AutoStock Intelligence — Especificação de requisitos

**Atualização documental:** 01/12/2026  
**Issue de origem:** AS-01  
**Consolidação acadêmica:** AS-11  
**Status:** catálogo de requisitos e critérios de verificação; os estados de implementação devem ser confirmados por Issue, PR e teste.

## 1. Objetivo e atores

Definir requisitos funcionais, regras de negócio e requisitos não funcionais do MVP.

Atores:
- **Administrador:** gerencia usuários e executa operações administrativas autorizadas.
- **Operador:** realiza operações cotidianas permitidas.
- **Sistema externo:** envia eventos autenticados por webhook.

## 2. Requisitos funcionais

| ID | Requisito | Descrição | Issues relacionadas |
|---|---|---|---|
| RF-01 | Autenticação | Autenticar usuários por credenciais e emitir token de acesso. | AS-03, AS-05 |
| RF-02 | Autorização | Restringir operações conforme papel e permissão. | AS-03, AS-05, AS-09 |
| RF-03 | Cadastro de produtos | Cadastrar produtos com SKU único, nome, categoria, preços e estoque mínimo. | AS-04, AS-05 |
| RF-04 | Consulta/edição de produtos | Consultar e atualizar dados cadastrais sem alterar saldo indevidamente. | AS-04, AS-05 |
| RF-05 | Entrada de estoque | Registrar recebimento e atualizar saldo com histórico. | AS-04, AS-05, AS-06 |
| RF-06 | Saída de estoque | Registrar retirada e impedir saldo negativo. | AS-04, AS-05, AS-06 |
| RF-07 | Histórico | Consultar movimentações com data, tipo, quantidade e motivo. | AS-04, AS-05, AS-06 |
| RF-08 | Importação | Importar CSV/XLSX com validação e preservação do saldo de produtos existentes. | AS-06 |
| RF-09 | Webhooks | Receber eventos externos autenticados e impedir processamento duplicado. | AS-06 |
| RF-10 | Alertas | Identificar produtos em estoque mínimo/zerado e exceções. | AS-06 |
| RF-11 | Dashboard | Apresentar indicadores operacionais derivados dos dados disponíveis. | AS-04, AS-05 |
| RF-12 | Previsão de demanda | Disponibilizar estimativa experimental baseada em modelo avaliado. | AS-07, AS-08 |
| RF-13 | Correção auditável | Corrigir entrada incorreta por movimentação compensatória, preservando o lançamento original e a trilha de auditoria. | AS-01, AS-04, AS-05, AS-09 |

## 3. Regras de negócio

- **RN-01:** SKU deve ser único e não vazio.
- **RN-02:** saldo não pode ficar negativo.
- **RN-03:** toda alteração de saldo deve possuir movimentação correspondente.
- **RN-04:** evento externo repetido com mesma identidade/conteúdo não pode duplicar movimentação.
- **RN-05:** operações protegidas devem validar autorização no backend.
- **RN-06:** importações devem validar extensão, estrutura, tipos e duplicidades.
- **RN-07:** correção histórica não deve apagar ou sobrescrever a movimentação original.
- **RN-08:** segredo JWT e token de webhook devem ser independentes e fornecidos por ambiente.

## 4. Requisitos não funcionais

As metas abaixo são critérios definidos para avaliação. Não devem ser marcadas como atendidas antes de medição.

| ID | Característica | Critério verificável | Evidência necessária | Estado |
|---|---|---|---|---|
| RNF-01 | Desempenho | `GET /produtos` p95 ≤ 1 s, com 1.000 produtos e 10 usuários concorrentes, em ambiente documentado. | Relatório de carga, hardware, versões e latências. | Pendente de medição. |
| RNF-02 | Segurança | Todas as operações críticas protegidas por autenticação/autorização; testes positivos e negativos. | Casos 401/403, revisão de rotas e auditoria. | Parcialmente coberto por testes; falta consolidar evidência integral. |
| RNF-03 | Confiabilidade | Nenhum saldo negativo, duplicidade ou gravação parcial nos cenários definidos de erro/rollback. | Testes de integração e concorrência. | Há testes de regras e rollback; cobertura integral a consolidar. |
| RNF-04 | Testabilidade | Pelo menos 70% de cobertura dos serviços centrais de negócio, com escopo explícito. | Relatório por módulo e regra de inclusão/exclusão. | Cobertura global local de 80%; escopo central ainda precisa ser formalizado. |
| RNF-05 | Usabilidade | Pelo menos 4 de 5 participantes completam 3 tarefas essenciais sem assistência, em até 5 min por tarefa. | Protocolo, participantes, tempos e resultados. | Pendente de teste com usuários. |

## 5. Priorização MoSCoW

- **Must Have:** RF-01 a RF-13 e requisitos de segurança/integridade necessários ao MVP.
- **Should Have:** filtros avançados, exportações e relatórios complementares.
- **Could Have:** notificações configuráveis e integrações adicionais.
- **Won't Have nesta versão:** ERP produtivo de terceiros, pagamentos, aplicativo nativo, operação offline complexa e garantia de previsão acurada sem dados adequados.

## 6. Critérios especiais para RF-13

A correção deve calcular:

```text
delta = quantidade_correta - quantidade_original
saldo_novo = saldo_atual + delta
```

A correção deve validar permissão, justificativa, saldo resultante, vínculo com a movimentação original e idempotência. O registro original permanece preservado. O ajuste de inventário por contagem física é uma operação distinta da correção de um lançamento histórico.

Os critérios detalhados e a implementação devem ser conferidos em [`contrato-rf13.md`](contrato-rf13.md) e nas Issues correspondentes.

## 7. Histórias e rastreabilidade

As histórias BDD estão em [`academico/historias-bdd.md`](academico/historias-bdd.md). A matriz de relação entre requisito, Issue, componente, teste e evidência está em [`academico/matriz-rastreabilidade.md`](academico/matriz-rastreabilidade.md).

## 8. Controle de alterações

Qualquer mudança de requisito deve atualizar este catálogo, a matriz de rastreabilidade, as histórias relacionadas e as Issues afetadas. Requisitos propostos não equivalem a funcionalidades implementadas.
