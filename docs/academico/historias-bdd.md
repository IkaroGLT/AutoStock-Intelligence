# AutoStock Intelligence — Histórias de Usuário e Cenários BDD

**Atualização:** 01/12/2026  
**Natureza:** especificação de comportamento esperado; cenários não são automaticamente evidência de execução.

## 1. Objetivo

Relacionar requisitos a objetivos de usuário e cenários verificáveis em Gherkin.

## 2. Histórias

### US-01 — Autenticar usuário (RF-01)

Como usuário cadastrado, quero entrar com minhas credenciais para acessar as funcionalidades permitidas.

```gherkin
Cenário: login válido
  Dado que existe um usuário ativo cadastrado
  Quando ele envia credenciais válidas
  Então a API deve autenticar o usuário
  E deve retornar um token de acesso válido
```

```gherkin
Cenário: credenciais inválidas
  Dado que o usuário informa credenciais incorretas
  Quando solicita autenticação
  Então a API deve rejeitar o login
  E não deve emitir token válido
```

### US-02 — Restringir operações por papel (RF-02)

Como administrador, quero que cada perfil tenha permissões específicas para proteger operações críticas.

```gherkin
Cenário: usuário sem permissão tenta operação administrativa
  Dado que o operador está autenticado
  Quando tenta executar uma operação exclusiva de administrador
  Então a API deve responder com acesso negado
  E nenhum dado deve ser alterado
```

### US-03 — Cadastrar produto (RF-03)

Como operador autorizado, quero cadastrar um produto para manter o catálogo atualizado.

```gherkin
Cenário: cadastro com SKU novo
  Dado que o SKU ainda não existe
  Quando envio os dados obrigatórios válidos
  Então o produto deve ser criado
  E deve estar disponível para consulta
```

```gherkin
Cenário: SKU duplicado
  Dado que já existe produto com o SKU informado
  Quando tento cadastrar outro produto com o mesmo SKU
  Então a operação deve ser rejeitada
  E o cadastro original deve permanecer inalterado
```

### US-04 — Registrar entrada (RF-05)

Como operador autorizado, quero registrar recebimento para atualizar o saldo e manter histórico.

```gherkin
Cenário: entrada válida
  Dado que o produto existe
  Quando registro uma entrada de quantidade positiva
  Então o saldo deve aumentar pela quantidade informada
  E uma movimentação deve ser registrada
```

### US-05 — Registrar saída sem saldo negativo (RF-06)

Como operador autorizado, quero impedir saídas superiores ao saldo disponível.

```gherkin
Cenário: saída maior que o saldo
  Dado que o produto possui 5 unidades
  Quando solicito uma saída de 6 unidades
  Então a operação deve ser rejeitada
  E o saldo deve permanecer em 5
```

### US-06 — Consultar histórico (RF-07)

Como usuário autorizado, quero consultar movimentações para investigar alterações no estoque.

```gherkin
Cenário: consultar histórico de produto
  Dado que existem movimentações registradas
  Quando consulto o histórico do produto
  Então a API deve retornar as movimentações autorizadas
  E cada registro deve preservar seus dados de auditoria
```

### US-07 — Importar planilha (RF-08)

Como administrador, quero importar uma planilha para cadastrar/atualizar produtos com validação.

```gherkin
Cenário: atualizar cadastro sem sobrescrever saldo
  Dado que um produto já possui saldo registrado
  Quando importo uma linha válida para seu SKU
  Então os dados cadastrais podem ser atualizados
  E o saldo existente deve ser preservado
```

### US-08 — Processar webhook idempotente (RF-09)

Como sistema externo, quero enviar eventos de movimentação sem duplicar operações em reenvios.

```gherkin
Cenário: evento repetido
  Dado que um evento foi processado com sucesso
  Quando o mesmo evento é reenviado com a mesma origem, identidade e conteúdo
  Então a API não deve criar uma segunda movimentação
```

### US-09 — Consultar alerta de estoque (RF-10)

Como operador, quero identificar produtos em estoque mínimo para priorizar reposição.

```gherkin
Cenário: produto no mínimo
  Dado que um produto ativo está com saldo igual ao estoque mínimo
  Quando consulto os alertas
  Então o produto deve aparecer na lista de atenção
```

### US-10 — Consultar indicadores (RF-11)

Como administrador, quero visualizar indicadores para acompanhar a operação.

```gherkin
Cenário: dashboard com dados disponíveis
  Dado que existem produtos e movimentações registrados
  Quando acesso o dashboard
  Então os indicadores devem refletir os dados retornados pela fonte configurada
```

### US-11 — Consultar previsão experimental (RF-12)

Como gestor, quero consultar estimativas de demanda quando houver modelo e dados válidos disponíveis.

```gherkin
Cenário: previsão disponível
  Dado que existe artefato de modelo compatível e dados de entrada válidos
  Quando solicito uma previsão
  Então o sistema deve retornar a estimativa e identificar o horizonte utilizado
  E deve informar limitações relevantes do resultado
```

### US-12 — Corrigir entrada com rastreabilidade (RF-13)

Como administrador autorizado, quero corrigir uma entrada incorreta sem apagar o lançamento original.

```gherkin
Cenário: correção compensatória válida
  Dado que uma entrada original foi registrada com quantidade 15
  E que o saldo atual permite uma compensação de menos 5 unidades
  Quando o administrador corrige a quantidade correta para 10 e informa o motivo
  Então o sistema deve registrar uma movimentação compensatória de menos 5
  E manter a movimentação original no histórico
  E registrar usuário, data, motivo e vínculo com o lançamento original
```

## 3. Relação resumida

| História | Requisitos | Área principal |
|---|---|---|
| US-01 | RF-01 | Autenticação |
| US-02 | RF-02 | Permissões |
| US-03 | RF-03/RF-04 | Produtos |
| US-04 | RF-05 | Estoque |
| US-05 | RF-06 | Estoque |
| US-06 | RF-07 | Histórico |
| US-07 | RF-08 | Importação |
| US-08 | RF-09 | Webhooks |
| US-09 | RF-10 | Alertas |
| US-10 | RF-11 | Dashboard |
| US-11 | RF-12 | ML |
| US-12 | RF-13 | Correção auditável |

## 4. Critério de uso

Cada cenário deve ser associado a um teste automatizado ou a um roteiro de validação manual. Não marcar cenário como aprovado apenas por estar descrito neste arquivo. Registrar resultado, data, versão/commit, ambiente e evidência.

## 5. Referências

- [`../requisitos.md`](../requisitos.md)
- [`../matriz-permissoes.md`](../matriz-permissoes.md)
- [`../contrato-rf13.md`](../contrato-rf13.md)
- [`../arquitetura.md`](../arquitetura.md)
