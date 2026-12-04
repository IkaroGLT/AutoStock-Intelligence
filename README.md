# AutoStock Intelligence

Sistema web de gerenciamento inteligente de estoque, desenvolvido para apoiar o controle de produtos, movimentações, acompanhamento de indicadores e previsão de demanda.

O projeto integra uma aplicação frontend em React e TypeScript, uma API backend em Python com FastAPI, banco de dados SQLite e um módulo de Machine Learning para previsão de demanda.

## Objetivos

- Gerenciar produtos e informações comerciais.
- Controlar entradas, saídas e ajustes de estoque.
- Manter histórico auditável das movimentações.
- Gerenciar usuários e permissões de acesso.
- Receber eventos de integrações externas por webhook.
- Disponibilizar indicadores e relatórios operacionais.
- Apoiar decisões de reposição por meio de previsões de demanda.

As previsões são ferramentas de apoio à decisão. O sistema não realiza compras nem movimentações de estoque automaticamente.

## Tecnologias utilizadas

| Camada           | Tecnologias                         |
| ---------------- | ----------------------------------- |
| Frontend         | React, TypeScript, Vite             |
| Interface        | Tailwind CSS, Base UI, Recharts     |
| Backend          | Python, FastAPI, Uvicorn            |
| Banco de dados   | SQLite                              |
| Autenticação     | JWT, Argon2                         |
| Machine Learning | Pandas, NumPy, Scikit-learn, Joblib |
| Testes backend   | Pytest                              |

## Estrutura do projeto

```text
AutoStock-Intelligence/
├── .github/
├── backend/
│   ├── app/
│   │   ├── alerts/
│   │   ├── auth/
│   │   ├── db/
│   │   ├── imports/
│   │   ├── previsoes/
│   │   ├── products/
│   │   ├── stock/
│   │   ├── webhooks/
│   │   └── main.py
│   ├── tests/
│   ├── requirements.txt
│   └── .env.example
├── docs/
│   ├── academico/
│   ├── arquitetura.md
│   ├── instalacao.md
│   ├── requisitos.md
│   ├── ml-avaliacao.md
│   ├── ml-dataset.md
│   └── ml-modelo.md
├── frontend/
│   ├── public/
│   ├── src/
│   ├── package.json
│   └── .env.example
├── ml/
│   ├── data/
│   ├── preprocessing/
│   ├── training/
│   ├── inference/
│   ├── models/
│   └── tests/
└── README.md
```

## Funcionalidades

### Produtos

- Cadastro e edição de produtos.
- Identificação por SKU e EAN.
- Informações de categoria e preços.
- Controle de situação dos produtos.

### Estoque

- Registro de entradas e saídas.
- Controle de saldo disponível.
- Configuração de estoque mínimo.
- Histórico de movimentações.
- Bloqueio de saídas superiores ao saldo disponível.
- Correção auditável de movimentações, conforme RF-13.

### Usuários e segurança

- Autenticação por JWT.
- Perfis ADMIN e OPERADOR.
- Controle de permissões por operação.
- Senhas armazenadas por hash.
- Autenticação independente para integrações via webhook.

### Relatórios e previsões

- Indicadores de estoque.
- Relatórios operacionais.
- Visualização de previsões de demanda.
- Recomendações indicativas de reposição.

### Importações e integrações

- API backend para importação de arquivos CSV e Excel.
- Recebimento de eventos externos via webhook.
- Controle de idempotência para evitar processamento duplicado.

**Limitação conhecida:** a interface de importação de arquivos permanece demonstrativa nesta versão. A seleção de arquivo no frontend não representa o processamento real pelo backend.

## Instalação

O guia completo de instalação, configuração e execução está em:

[`docs/instalacao.md`](docs/instalacao.md)

Resumo do procedimento:

1. Clonar o repositório.
2. Criar e ativar o ambiente virtual Python.
3. Instalar as dependências do backend.
4. Configurar as variáveis de ambiente.
5. Inicializar o banco SQLite.
6. Criar o primeiro administrador.
7. Instalar as dependências do frontend.
8. Iniciar backend e frontend.

### Requisitos de referência

Ambiente utilizado durante o desenvolvimento:

- Python 3.14.6
- Node.js 26.12.1
- npm 11.20.0

As versões acima representam o ambiente de referência do projeto, não uma garantia de compatibilidade com todas as versões futuras.

## Execução rápida

### Backend

No terminal:

```powershell
cd backend

python -m venv .venv
.\.venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt
```

Configure as variáveis de ambiente conforme `docs/instalacao.md`.

Inicialize o banco:

```powershell
python -m app.db.init_db
```

Crie o primeiro administrador:

```powershell
python -m app.auth.bootstrap_admin
```

Inicie a API:

```powershell
uvicorn app.main:app --reload
```

API local:

```text
http://127.0.0.1:8000
```

Documentação interativa:

```text
http://127.0.0.1:8000/docs
```

### Frontend

Em outro terminal:

```powershell
cd frontend

npm ci
npm run dev
```

A aplicação estará disponível normalmente em:

```text
http://localhost:5173
```

## Testes e validações

### Backend

Na pasta `backend`, com o ambiente virtual ativado:

```powershell
python -m pytest
```

Para executar os testes com cobertura, caso o pacote `pytest-cov` esteja instalado:

```powershell
python -m pytest --cov=app --cov-report=term-missing
```

### Frontend

Na pasta `frontend`:

```powershell
npm run lint
npm run build
```

O frontend não possui atualmente um script `npm test` definido no `package.json`.

### Machine Learning

Na raiz do projeto, com o ambiente Python que contém as dependências de ML:

```powershell
py -m pytest ml/tests -v
```

Consulte a documentação específica:

- [Dataset](docs/ml-dataset.md)
- [Modelo](docs/ml-modelo.md)
- [Avaliação](docs/ml-avaliacao.md)

## Machine Learning

O módulo utiliza dados sintéticos para preparação, treinamento e avaliação experimental.

Modelo registrado:

- Algoritmo: HistGradientBoosting.
- Versão: `demand-v1-fd6bc337`.
- Produtos utilizados no dataset: 20.
- Registros de demanda diária: 14.596.
- Horizonte avaliado: 7 dias.

No conjunto de teste, o modelo apresentou WAPE de 25,6%, comparado a 30,3% do baseline de média móvel de 28 dias.

Esses resultados são experimentais e restritos aos dados sintéticos utilizados. Não comprovam desempenho equivalente em ambientes comerciais com vendas reais.

## Documentação adicional

| Documento                                                   | Descrição                              |
| ----------------------------------------------------------- | -------------------------------------- |
| [Instalação](docs/instalacao.md)                            | Configuração e execução local          |
| [Arquitetura](docs/arquitetura.md)                          | Organização técnica do sistema         |
| [Requisitos](docs/requisitos.md)                            | Requisitos funcionais e não funcionais |
| [Permissões](docs/matriz-permissoes.md)                     | Matriz de acesso                       |
| [Segurança](docs/seguranca-autenticacao.md)                 | Autenticação e segurança               |
| [Integrações](docs/seguranca-integracoes.md)                | Segurança de integrações               |
| [Avaliação de ML](docs/ml-avaliacao.md)                     | Resultados experimentais               |
| [Qualidade acadêmica](docs/academico/qualidade-iso25010.md) | Avaliação de qualidade                 |

## Limitações conhecidas

- O dataset de Machine Learning é sintético.
- As previsões são indicativas e não executam operações automaticamente.
- A interface de importação de arquivos ainda é demonstrativa.
- A avaliação de desempenho em ambiente de produção não foi realizada nesta versão.
- A aplicação utiliza SQLite para persistência local.

## Projeto acadêmico

AutoStock Intelligence — Sistema de gerenciamento inteligente de estoque.

Repositório:

https://github.com/IkaroGLT/AutoStock-Intelligence
