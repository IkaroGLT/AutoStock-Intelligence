# AutoStock Intelligence — Relatório de Validação da Necessidade

**Issue:** AS-11  
**Período de coleta:** 13 a 17/11/2026  
**Atualização documental:** 01/12/2026

## 1. Objetivo

Analisar respostas de pessoas com experiência prática em controle de estoque para verificar se dificuldades inicialmente identificadas aparecem em contextos reais. A pesquisa valida a relevância do problema investigado, não a eficácia do AutoStock Intelligence.

## 2. Metodologia

Foi aplicado questionário exploratório sobre registro de entradas e saídas, frequência de conferência física, erros comuns, correções, alertas e interesse em dados históricos para previsão.

A amostragem foi não probabilística, por conveniência. A análise é qualitativa e descritiva.

## 3. Participação e consentimento

| Registro | Situação |
|---|---|
| Registros recebidos | 5 |
| Com consentimento e incluídos | 4 |
| Sem consentimento e excluído | 1 |

A análise considera exclusivamente as quatro respostas consentidas. Não são publicados dados que identifiquem participantes.

## 4. Resultados por tema

### 4.1. Frequência de conferência física

Todos os quatro participantes incluídos relataram realizar conferências físicas diariamente. Esse resultado evidencia que a conferência frequente faz parte da rotina dos participantes consultados, mas não permite estimar a frequência em toda a população de empresas.

### 4.2. Erros e dificuldades

Foram relatados:
- contagem manual e necessidade de recontagem;
- divergências entre estoque físico e registros;
- erros relacionados a saídas de produtos;
- inconsistências no cadastro de grades e quantidades;
- dificuldades de organização de produtos e tamanhos;
- comparação com documentos fiscais e novas contagens para investigar divergências.

### 4.3. Procedimentos de correção

Os relatos indicaram que divergências podem exigir novas contagens e conferência de registros/documentos. Isso reforça a importância de manter histórico e rastreabilidade, sem apagar o lançamento original.

### 4.4. Alertas e reposição

Foram mencionadas necessidades de acompanhar quantidades disponíveis, estoque mínimo e produtos que precisam de reposição.

### 4.5. Ferramentas utilizadas

Os participantes mencionaram processos manuais, planilhas e sistemas informatizados, incluindo referências a SAP associado ao Disklog e DataCash. A presença de ferramentas digitais não elimina, por si só, divergências ou necessidade de conferência.

### 4.6. Dados históricos e previsão

Houve manifestações de interesse no uso de dados históricos como apoio à previsão. Interesse declarado não é validação da precisão de um modelo nem comprovação de disponibilidade de dados adequados.

## 5. Consolidação dos achados

| Achado qualitativo | Implicação para o projeto |
|---|---|
| Conferência física diária relatada pelos quatro participantes | Indicadores e rastreabilidade podem apoiar conferências direcionadas. |
| Divergências entre registros e estoque físico | Necessidade de histórico e mecanismos de investigação. |
| Erros em saídas e cadastro | Validação de entrada e regras de integridade. |
| Recontagem e comparação com documentos | Preservação da trilha de auditoria. |
| Interesse em estoque mínimo/reposição | Alertas e indicadores operacionais. |
| Interesse em análise histórica | Investigar previsão como apoio, condicionada à qualidade dos dados. |

## 6. Relação com a solução proposta

A pesquisa é coerente com a proposta de centralizar produtos e movimentações, preservar histórico, controlar permissões, importar dados, processar integrações e apresentar indicadores.

Ela não comprova que o sistema reduz tempo, elimina erros, substitui inventário ou melhora a precisão de reposição. Esses resultados exigem avaliação técnica e operacional própria.

## 7. Relação com requisitos

- **RF-01/RF-02:** controle de acesso e responsabilidade por operações.
- **RF-03/RF-04:** cadastro consistente de produtos.
- **RF-05/RF-06/RF-07:** registro, saldo e histórico.
- **RF-08/RF-09:** automação de importações e integrações.
- **RF-10/RF-11:** monitoramento e indicadores.
- **RF-12:** investigação experimental de previsão.
- **RF-13:** correção rastreável de lançamentos incorretos.

## 8. Limitações e ameaças à validade

1. Amostra pequena: quatro respostas consentidas.
2. Amostragem não probabilística: não permite generalização estatística.
3. Respostas autorrelatadas: não foram observados diretamente os processos de cada participante.
4. Contextos operacionais distintos: ferramentas e rotinas variam.
5. Interesse em previsão não comprova viabilidade técnica nem acurácia.
6. O questionário valida a existência percebida de necessidades, não a eficácia do produto.

## 9. Conclusão

As respostas analisadas fornecem evidências qualitativas de que conferências frequentes, divergências, erros de registro e necessidades de reposição aparecem nas rotinas dos participantes consultados. Os achados são compatíveis com a motivação do AutoStock Intelligence e ajudam a justificar funcionalidades de rastreabilidade, integridade e monitoramento.

A conclusão deve ser interpretada dentro dos limites da amostra. A eficácia do sistema e os benefícios esperados permanecem sujeitos a testes e medições.

## 10. Referências

- [`contextualizacao.md`](contextualizacao.md)
- [`elicitacao-requisitos.md`](elicitacao-requisitos.md)
- [`../requisitos.md`](../requisitos.md)
- [`matriz-rastreabilidade.md`](matriz-rastreabilidade.md)
- [Issue AS-11](https://github.com/IkaroGLT/AutoStock-Intelligence/issues/11)
