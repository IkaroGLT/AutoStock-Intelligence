# AutoStock Intelligence — Estratégia de Testes e Validação

**Atualização:** 01/12/2026  
**Relacionada:** AS-09, AS-10 e AS-11

## 1. Objetivo

Definir níveis de teste, isolamento, critérios de aprovação e evidências para validar regras de negócio, API, interface, segurança, desempenho e módulo ML.

## 2. Níveis de teste

- **Unitário:** valida funções e serviços isoladamente, com dependências controladas quando necessário.
- **Integração:** valida API, banco SQLite temporário, autenticação, transações e comunicação entre módulos.
- **API/HTTP:** valida endpoints reais via cliente HTTP de teste, status, payloads e permissões.
- **E2E:** percorre fluxos reais da interface e backend integrado.
- **Não funcional:** segurança, desempenho, confiabilidade e usabilidade.
- **ML:** valida preparação, treino, inferência, consistência dos dados e métricas em partição apropriada.

## 3. Isolamento e dados de teste

Testes de backend devem utilizar banco temporário/is olado, sem modificar a base de desenvolvimento do usuário. Dados de teste devem representar regras reais do sistema. Não se deve criar teste que apenas valida uma constante definida no próprio teste sem exercitar código de produção.

Credenciais de CI são exclusivas do ambiente automatizado e nunca devem ser utilizadas em produção.

## 4. Cobertura funcional conhecida

Os testes compartilhados incluem autenticação, permissões, usuários, produtos, estoque, correções, importação, webhooks e alertas. A suíte backend local executada em 30/11/2026 apresentou 161 testes aprovados e 29 avisos.

A cobertura global registrada foi de 80% para `app`. O valor é agregado e não prova, por si só, a meta de 70% dos serviços centrais. A equipe deve publicar relatório por módulo, explicitar os módulos centrais e justificar exclusões. Módulos de baixa cobertura, como previsão, e utilitários não devem ser ocultados sem justificativa técnica.

## 5. Estratégia por domínio

| Domínio | Casos relevantes |
|---|---|
| Autenticação | credenciais válidas/inválidas, token ausente, expirado, malformado, usuário inativo |
| Autorização | ADMIN/OPERADOR, acesso negado, endpoint protegido |
| Produtos | cadastro, SKU duplicado, consulta, atualização, validação de campos |
| Estoque | entrada, saída, saldo insuficiente, histórico, rollback |
| Importação | CSV/XLSX, cabeçalho inválido, duplicidade, preservação de saldo, rollback |
| Webhooks | token, payload inválido, idempotência, conflito de evento, reprocessamento |
| Alertas | estoque mínimo, produto inativo, resumo de exceções |
| RF-13 | permissão, delta, saldo negativo, histórico original, duplicidade e rollback |
| Previsão | dados ausentes, formato inválido, artefato ausente, inferência reproduzível |

## 6. Particionamento de equivalência e valor-limite

Aplicar classes válidas e inválidas para quantidades, SKU, saldo, estoque mínimo, token, arquivos e permissões. Os limites devem incluir quantidade zero, saldo exato, tentativa de exceder saldo, tamanho máximo de arquivo e campos obrigatórios ausentes.

A matriz detalhada está em [`matriz-rastreabilidade.md`](matriz-rastreabilidade.md).

## 7. E2E e usabilidade

Os testes E2E devem executar fluxos de interface reais, como login, consulta/cadastro de produto, entrada/saída e consulta de alertas. Build e ESLint não são E2E.

A avaliação de usabilidade exige protocolo com tarefas, participantes, tempos, taxa de conclusão e registro de dificuldades. Não há evidência consolidada de sessões de usabilidade nesta atualização.

## 8. Segurança

A validação deve incluir:
- autenticação e autorização em rotas críticas;
- usuário inativo e token inválido/expirado;
- segredo ausente ou fraco;
- token de webhook ausente/incorreto e separação do JWT;
- payloads inválidos, campos extras e limites de entrada;
- dependências vulneráveis;
- análise estática e revisão de achados.

A execução de 01/12/2026 mostrou `pip-audit` sem vulnerabilidades conhecidas e a etapa Bandit bloqueante para severidade alta aprovada. O relatório completo Bandit identificou achados de baixa/média severidade; esses achados precisam de triagem, não devem ser declarados corrigidos sem análise.

## 9. Desempenho

O RNF-01 estabelece p95 de até 1 segundo para `GET /produtos`, com 1.000 produtos e 10 usuários concorrentes. A medição deve registrar hardware, sistema operacional, versões, banco, configuração, ferramenta, número de requisições, latências e percentis. Não há resultado formal apresentado nesta atualização.

## 10. Machine Learning

Os testes ML devem separar dados de treino e teste temporalmente, comparar baseline, registrar métricas e verificar ausência de vazamento de dados. Dados sintéticos devem ser identificados. Um resultado de inferência local não substitui métricas de avaliação.

## 11. CI e evidências

A execução `46639696233` falhou no Ruff antes de iniciar pytest, portanto não produziu cobertura naquela execução. O job de segurança concluiu, mas a etapa de relatório Bandit registrou código de saída 1 por achados tolerados pela configuração. O workflow foi ajustado em revisão; é necessária nova execução integral para declarar CI aprovado.

## 12. Critérios de saída

Uma atividade só pode ser marcada como concluída quando:
- testes previstos foram executados;
- resultados reais foram registrados;
- falhas foram corrigidas ou aceitas formalmente;
- evidências são reproduzíveis;
- limitações e ambiente estão documentados.

## 13. Referências

- [`../requisitos.md`](../requisitos.md)
- [`matriz-rastreabilidade.md`](matriz-rastreabilidade.md)
- [`qualidade-iso25010.md`](qualidade-iso25010.md)
- [AS-09](https://github.com/IkaroGLT/AutoStock-Intelligence/issues/9)
- [AS-10](https://github.com/IkaroGLT/AutoStock-Intelligence/issues/10)
