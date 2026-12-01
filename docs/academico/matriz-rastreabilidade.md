# AutoStock Intelligence — Matriz de Rastreabilidade

**Atualização:** 01/12/2026  
**Status:** matriz consolidada para revisão; evidências devem apontar para execuções verificáveis.

## 1. Objetivo e convenções

Relacionar necessidades, requisitos, histórias, Issues, componentes e testes.  
Estados:
- **Implementado/relatado:** há evidência de código ou teste compartilhada, mas pode depender de revisão/merge.
- **Em integração:** desenvolvimento em branch ainda não consolidada.
- **Planejado/experimental:** requisito descrito sem comprovação suficiente de implementação/homologação.
- **Pendente de evidência:** execução/medição não apresentada.

## 2. Evidências da elicitação

| Achado | Origem | Requisitos relacionados |
|---|---|---|
| Quatro participantes consentidos relataram conferência física diária | Questionário AS-11 | RF-07, RF-10, RF-11 |
| Divergências entre registros e quantidades físicas | Questionário AS-11 | RF-05, RF-06, RF-07, RF-13 |
| Erros em saídas e cadastros | Questionário AS-11 | RF-03 a RF-07 |
| Necessidade de estoque mínimo e reposição | Questionário AS-11 | RF-10, RF-11, RF-12 |
| Interesse em dados históricos | Questionário AS-11 | RF-12 |

## 3. Matriz principal

| Requisito | História | Issue(s) | Componente/área | Teste/evidência | Situação conhecida |
|---|---|---|---|---|---|
| RF-01 Autenticação | US-01 | AS-03/05 | `app.auth`, serviço de sessão frontend | `test_auth.py`; testes de login/token | Backend implementado e testado localmente. |
| RF-02 Autorização | US-02 | AS-03/05/09 | `app.auth.permissions`, dependências | testes 401/403 e papéis | Cobertura existente; consolidar evidência por endpoint. |
| RF-03 Produtos | US-03 | AS-04/05 | `app.products` | testes de serviço e API | Testes de serviço/API relatados. |
| RF-04 Consulta/edição | US-03 | AS-04/05 | `app.products`, frontend | testes API e integração | Integração frontend em andamento. |
| RF-05 Entrada | US-04 | AS-05/06 | `app.stock` | testes de serviço/API | Testes automatizados relatados. |
| RF-06 Saída | US-05 | AS-05/06 | `app.stock` | testes de saldo e API | Testes automatizados relatados. |
| RF-07 Histórico | US-06 | AS-05/06 | `app.stock`, rotas de histórico | testes API/serviço | Testes relatados; validar telas. |
| RF-08 Importação | US-07 | AS-06 | `app.imports` | `test_imports.py` | Testes CSV/XLSX e rollback relatados. |
| RF-09 Webhooks | US-08 | AS-06 | `app.webhooks` | `test_webhook_auth.py` | Autenticação, idempotência e reprocessamento testados. |
| RF-10 Alertas | US-09 | AS-06 | `app.alerts` | testes de alertas/resumo | Testes relatados. |
| RF-11 Dashboard | US-10 | AS-04/05 | frontend e API | teste de integração/E2E pendente | Não declarar validado ponta a ponta. |
| RF-12 Previsão | US-11 | AS-07/08 | `app.previsoes`, `ml/` | teste estrutural e experimento local | Experimental; dados sintéticos; métricas de acurácia não consolidadas. |
| RF-13 Correção | US-12 | AS-01/04/05/09 | estoque e auditoria | testes de correção/rollback | Verificar implementação e evidência final antes de marcar concluído. |

## 4. Requisitos não funcionais

| RNF | Evidência necessária | Evidência conhecida | Estado |
|---|---|---|---|
| RNF-01 Desempenho | p95, carga, ambiente e configuração | Nenhuma medição formal apresentada | Pendente |
| RNF-02 Segurança | testes de autenticação/autorização, auditoria e revisão | Testes de auth/webhook e pipeline de dependências/Bandit parcial | Parcial |
| RNF-03 Confiabilidade | testes de rollback, idempotência, concorrência | Testes de rollback/idempotência relatados | Parcial; consolidar escopo |
| RNF-04 Cobertura | relatório por serviços centrais e limiar | 80% global local em `app`; 161 testes aprovados | Parcial; escopo central precisa ser explicitado |
| RNF-05 Usabilidade | sessões observadas com tarefas e tempos | Sem relatório de sessões | Pendente |

## 5. Evidências de execução conhecidas

| Evidência | Resultado | Limite |
|---|---|---|
| Suíte backend local (30/11/2026) | 161 passed, 29 warnings | Não comprova E2E frontend. |
| Cobertura local | 80% global do pacote `app` | Não equivale automaticamente a 70% de cada serviço central. |
| GitHub Actions run 46639696233 (01/12/2026) | Backend interrompido no Ruff E402 antes de pytest; security job concluiu com anotações de Bandit report | Não é execução integral aprovada. |
| `pip-audit` no CI | Sem vulnerabilidades conhecidas reportadas naquela execução | Não substitui revisão de segurança da aplicação. |
| Bandit bloqueante `-lll` | Passou naquela execução | Relatório completo encontrou achados de baixa/média severidade. |
| Inferência local ML | Exemplo experimental com dados sintéticos | Não é métrica de acurácia nem validação em dados reais. |

## 6. Particionamento e valores-limite

| Campo/regra | Partições válidas | Partições inválidas/limites |
|---|---|---|
| Quantidade de entrada/saída | inteiro positivo | zero, negativo, texto, decimal quando não permitido |
| SKU | único e não vazio | vazio, duplicado, espaços inválidos |
| Saldo após saída | saldo suficiente | saída igual ao saldo (limite válido) e superior ao saldo (inválido) |
| Estoque mínimo | quantidade acima, igual ou abaixo do mínimo | valores negativos/inválidos |
| Webhook | token correto e evento válido | token ausente/incorreto, evento duplicado ou conflitante |
| Importação | CSV/XLSX válido | extensão não suportada, cabeçalho ausente, linha inválida, duplicidade |
| Autorização | papel com permissão | usuário anônimo, inativo ou sem permissão |

Essas classes orientam testes; cada caso deve ter resultado observado registrado em relatório de execução.

## 7. Critérios de completude

Um requisito só é considerado rastreado quando possui:
1. origem/justificativa;
2. história ou fluxo;
3. Issue responsável;
4. componente correspondente;
5. caso de teste;
6. resultado observado;
7. evidência reproduzível (execução, log, relatório ou PR).

## 8. Referências

- [`../requisitos.md`](../requisitos.md)
- [`historias-bdd.md`](historias-bdd.md)
- [`estrategia-testes.md`](estrategia-testes.md)
- [`validacao-as11.md`](validacao-as11.md)
- [Issue AS-11](https://github.com/IkaroGLT/AutoStock-Intelligence/issues/11)
