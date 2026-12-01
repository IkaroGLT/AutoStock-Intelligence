# AutoStock Intelligence — Elicitação de Requisitos

**Issue:** AS-11  
**Atualização:** 01/12/2026

## 1. Objetivo

Registrar as técnicas utilizadas para compreender o problema e derivar requisitos. A AS-11 solicita pelo menos duas técnicas, com objetivo, público/material, procedimento, resultados e limitações.

## 2. Público e problema

O público de interesse compreende pessoas que cadastram produtos, registram movimentações, conferem estoque ou acompanham reposição. O problema investigado envolve divergências entre quantidades físicas e registros, erros operacionais e dificuldade de identificar necessidades de reposição.

## 3. Técnica A — Análise documental

**Objetivo:** compreender processos, estruturas de dados, regras de negócio e lacunas dos sistemas de referência.

**Material registrado no plano da AS-01:** README, documentação de arquitetura, esquema SQL, rotas da API, documentação de integração e testes dos projetos de referência.

**Procedimento:** leitura de documentação e código, identificação de entidades e endpoints, comparação das regras de movimentação e identificação de necessidades de autenticação, integridade, idempotência e auditoria.

**Resultados registrados:** necessidade de SKU único, controle de saldo, histórico de movimentações, autenticação de usuários, separação de credenciais de integração, importação, processamento de eventos externos e correções rastreáveis.

**Limitação:** o registro é uma síntese documental da análise da equipe; não equivale a auditoria independente de todos os sistemas de origem.

## 4. Técnica B — Questionário com potenciais usuários

### 4.1. Desenho e aplicação

- **Período:** 13 a 17/11/2026.
- **Registros recebidos:** 5.
- **Respostas incluídas:** 4, mediante consentimento.
- **Exclusão:** 1 registro sem consentimento.
- **Amostragem:** exploratória e não probabilística.
- **Público:** pessoas com experiência prática em controle de estoque.

### 4.2. Procedimento

Foi aplicado questionário para identificar como os participantes registram entradas e saídas, a frequência de conferência física, dificuldades operacionais, procedimentos de correção, alertas desejados e percepção sobre uso de histórico para previsão de demanda.

### 4.3. Resultados sintetizados

Todos os quatro participantes consentidos relataram conferências físicas diárias. Os relatos mencionaram contagem manual, divergências entre quantidades físicas e registros, erros em saídas e cadastros, organização de produtos/tamanhos e necessidade de contagens adicionais para investigar diferenças.

Também foram relatadas necessidades de acompanhar estoque mínimo, quantidades disponíveis e reposição. Foram mencionadas ferramentas variadas, incluindo planilhas e sistemas informatizados.

A análise por tema, com limitações, está em [`validacao-as11.md`](validacao-as11.md).

## 5. Consolidação das técnicas

| Necessidade observada/documentada | Requisito relacionado |
|---|---|
| Identificar quem pode operar o sistema | RF-01 e RF-02 |
| Organizar dados de produtos | RF-03 e RF-04 |
| Registrar entradas e saídas com consistência | RF-05 e RF-06 |
| Investigar divergências e correções | RF-07 e RF-13 |
| Reduzir retrabalho de cadastro/importação | RF-08 |
| Integrar eventos externos sem duplicidade | RF-09 |
| Acompanhar níveis mínimos e exceções | RF-10 e RF-11 |
| Investigar apoio preditivo com dados históricos | RF-12 |

A relação indica coerência entre necessidades e requisitos; não demonstra que a solução resolveu os problemas.

## 6. Evidências e privacidade

Os dados individuais e a exportação original do formulário devem permanecer sob acesso restrito da equipe. O repositório público contém apenas sínteses agregadas e anonimizadas. Não devem ser incluídos nomes, e-mails, telefones ou identificadores pessoais.

## 7. Situação

- [x] Análise documental registrada.
- [x] Questionário aplicado e sintetizado.
- [x] Limitações da amostra explicitadas.
- [x] Relação entre achados e requisitos documentada.
- [ ] Aprovação formal do conjunto de requisitos pela equipe, se ainda não registrada.
- [ ] Complementação de evidências de validação de produto em testes de usabilidade.

## 8. Referências

- [`../elicitacao-escopo.md`](../elicitacao-escopo.md)
- [`../requisitos.md`](../requisitos.md)
- [`validacao-as11.md`](validacao-as11.md)
- [`matriz-rastreabilidade.md`](matriz-rastreabilidade.md)
- [Issue AS-11](https://github.com/IkaroGLT/AutoStock-Intelligence/issues/11)
