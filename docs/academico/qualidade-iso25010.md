# AutoStock Intelligence — Avaliação de Qualidade com base na ISO/IEC 25010

**Atualização:** 01/12/2026  
**Natureza:** avaliação documental preliminar; não constitui certificação de conformidade.

## 1. Objetivo

Organizar critérios de qualidade aplicáveis ao AutoStock Intelligence, relacionando características do produto a requisitos, métodos de avaliação e evidências disponíveis.

## 2. Método e estados

Cada característica deve ser avaliada com evidência observável. Estados utilizados:
- **Evidenciado parcialmente:** existem testes ou artefatos, mas o critério completo não foi demonstrado.
- **Pendente:** não há medição ou teste suficiente.
- **Não aplicável:** exige justificativa.

A existência de código não comprova qualidade. A execução de lint/build não substitui avaliação funcional, segurança, usabilidade ou desempenho.

## 3. Adequação funcional

**Objetivo:** verificar se as funções atendem aos requisitos RF-01 a RF-13.

**Evidências disponíveis:** testes backend relatados para autenticação, produtos, estoque, importações, webhooks e alertas. A integração frontend/API está em evolução e deve ser validada por fluxo.

**Situação:** parcialmente evidenciada. A matriz de rastreabilidade deve vincular cada requisito a teste e resultado.

## 4. Eficiência de desempenho — RNF-01

**Meta:** `GET /produtos` p95 ≤ 1 segundo com 1.000 produtos e 10 usuários concorrentes.

**Método:** preparar banco com volume especificado, executar carga controlada, aquecer a aplicação, realizar múltiplas rodadas e registrar p50/p95/p99, taxa de erro, hardware, versões e configuração.

**Situação:** pendente. Nenhuma medição formal foi apresentada nesta atualização.

## 5. Segurança — RNF-02

**Critérios:** autenticação obrigatória em rotas protegidas, autorização por papel, tratamento de usuários inativos, segredos fora do código, proteção independente de webhook e validação de entradas.

**Evidências disponíveis:** testes de autenticação e autorização, testes de token de webhook, auditoria `pip-audit` sem vulnerabilidades conhecidas na execução de 01/12/2026 e etapa Bandit bloqueante de alta severidade aprovada.

**Limitações:** o relatório completo Bandit apontou achados de baixa/média severidade. A auditoria de dependências não substitui revisão de autorização e lógica. A execução de CI ainda precisa ser concluída integralmente.

**Situação:** parcialmente evidenciada.

## 6. Confiabilidade e integridade — RNF-03

**Critérios:** saldo não negativo, operações transacionais, rollback, idempotência e preservação do histórico.

**Evidências disponíveis:** testes relatados para movimentos, importações, webhooks e rollback.

**Pendências:** consolidar os casos, registrar cobertura dos cenários críticos e avaliar concorrência com evidência reproduzível.

**Situação:** parcialmente evidenciada.

## 7. Usabilidade e capacidade de interação — RNF-05

**Meta:** pelo menos 4 de 5 participantes concluem três tarefas essenciais sem assistência, em até cinco minutos por tarefa.

**Método:** roteiro padronizado, consentimento, participantes anonimizados, medição de tempo, conclusão e dificuldades.

**Situação:** pendente. O questionário da AS-11 valida necessidades, não usabilidade do produto.

## 8. Manutenibilidade e testabilidade — RNF-04

**Meta:** pelo menos 70% de cobertura dos serviços centrais de negócio, com escopo definido.

**Evidência disponível:** execução local com 161 testes aprovados, 29 avisos e 80% de cobertura global do pacote `app`.

**Limitação importante:** cobertura global não equivale automaticamente à meta dos serviços centrais. É necessário definir quais módulos compõem o núcleo de negócio e apresentar cobertura por módulo, sem exclusões arbitrárias. `app.previsoes` apresenta cobertura inferior e precisa ser tratada conforme responsabilidade do módulo ML.

**Situação:** parcialmente evidenciada.

## 9. Compatibilidade e portabilidade

O sistema utiliza frontend web, API FastAPI e SQLite. A execução em ambiente local e o CI devem ser documentados por versões de Python/Node, sistema operacional e variáveis. A falha atual do pipeline impede afirmar que a automação está validada integralmente.

**Situação:** parcialmente evidenciada.

## 10. Quadro consolidado

| Característica | Evidência atual | Situação |
|---|---|---|
| Adequação funcional | Testes backend em domínios centrais; integração frontend parcial | Parcial |
| Desempenho | Sem relatório de carga | Pendente |
| Segurança | Testes de auth/webhook e auditorias estáticas/dependências parciais | Parcial |
| Confiabilidade | Testes de transação, rollback e idempotência relatados | Parcial |
| Usabilidade | Questionário de necessidade, sem teste de tarefas na interface | Pendente |
| Manutenibilidade/testabilidade | 80% global, 161 testes; escopo central por definir | Parcial |
| Portabilidade | Execução local e pipeline em ajuste | Parcial |

## 11. Riscos de qualidade

- Interpretar cobertura global como cobertura central sem delimitação.
- Considerar build frontend como evidência E2E.
- Tratar auditoria de dependências como segurança completa.
- Tratar inferência sintética como validação de modelo.
- Omitir limitações ou resultados negativos.
- Documentar como implementada uma funcionalidade existente apenas em branch não integrada.

## 12. Próximas ações

1. Definir e justificar escopo dos serviços centrais.
2. Obter execução integral aprovada do GitHub Actions.
3. Triar achados Bandit.
4. Executar E2E dos fluxos prioritários.
5. Medir desempenho conforme RNF-01.
6. Conduzir teste de usabilidade conforme RNF-05.
7. Completar relatório experimental ML com dados, metodologia e métricas reais.

## 13. Referências

- [`../requisitos.md`](../requisitos.md)
- [`estrategia-testes.md`](estrategia-testes.md)
- [`matriz-rastreabilidade.md`](matriz-rastreabilidade.md)
- [ISO/IEC 25010 — Systems and software engineering](https://www.iso.org/standard/78176.html)
