# AutoStock Intelligence — Frontend

Aplicação web do AutoStock Intelligence, desenvolvida com React, TypeScript e Vite.

O frontend oferece a interface de gerenciamento de produtos, estoque, relatórios, usuários e previsões de demanda, consumindo os serviços disponibilizados pela API FastAPI.

## Tecnologias

- React 19
- TypeScript 6
- Vite 8
- Tailwind CSS 4
- Base UI
- Recharts
- Lucide React

## Requisitos

Ambiente de referência:

- Node.js 26.12.1
- npm 11.20.0

## Instalação

A partir da raiz do repositório:

```powershell
cd frontend
npm ci
```

## Configuração

O endereço da API é configurado pela variável:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

O arquivo `.env.example` contém o modelo dessa configuração.

Para criar uma configuração local:

```powershell
Copy-Item .env.example .env.local
```

O arquivo `.env.local` é ignorado pelo Git.

A variável `VITE_API_BASE_URL` é utilizada pelo Vite durante a execução e compilação do frontend.

Não coloque senhas, tokens JWT ou segredos de integração em variáveis `VITE_*`, pois elas podem ser expostas no código entregue ao navegador.

## Execução em desenvolvimento

```powershell
npm run dev
```

Endereço padrão:

```text
http://localhost:5173
```

A API backend deve estar em execução e acessível pelo endereço configurado em `VITE_API_BASE_URL`.

## Scripts disponíveis

| Comando           | Finalidade                                  |
| ----------------- | ------------------------------------------- |
| `npm run dev`     | Inicia o servidor de desenvolvimento        |
| `npm run build`   | Executa verificação TypeScript e compilação |
| `npm run lint`    | Executa análise estática ESLint             |
| `npm run preview` | Executa uma prévia da compilação            |

## Compilação

Para validar a compilação:

```powershell
npm run build
```

Os arquivos gerados ficam na pasta:

```text
dist/
```

## Verificação de qualidade

Execute:

```powershell
npm run lint
npm run build
```

O projeto não possui atualmente um script `npm test` configurado.

## Integração com o backend

O frontend utiliza a API do AutoStock Intelligence.

O backend disponibiliza o endpoint de saúde:

```http
GET /health
```

Documentação interativa da API:

```text
http://127.0.0.1:8000/docs
```

Para executar e configurar o backend, consulte:

[`../docs/instalacao.md`](../docs/instalacao.md)

## Observações

- O backend precisa estar em execução para que as operações integradas funcionem.
- A interface de importação de arquivos é demonstrativa nesta versão.
- As previsões de demanda utilizam dados sintéticos e são indicativas.
