# Guia de instalação — AutoStock Intelligence

Este documento apresenta os procedimentos para configurar, instalar e executar o AutoStock Intelligence em ambiente Windows utilizando PowerShell.

## 1. Requisitos

### Software necessário

- Git
- Python
- Node.js
- npm

### Ambiente de referência

| Ferramenta     | Versão utilizada |
| -------------- | ---------------- |
| Python         | 3.14.6           |
| Node.js        | 26.12.1          |
| npm            | 11.20.0          |
| Banco de dados | SQLite           |

As versões indicadas correspondem ao ambiente utilizado durante o desenvolvimento e validação do projeto.

## 2. Clonar o repositório

Abra o PowerShell e execute:

```powershell
git clone https://github.com/IkaroGLT/AutoStock-Intelligence.git

cd AutoStock-Intelligence
```

## 3. Configurar o backend

Entre na pasta do backend:

```powershell
cd backend
```

### 3.1 Criar ambiente virtual

```powershell
python -m venv .venv
```

Ative o ambiente:

```powershell
.\.venv\Scripts\Activate.ps1
```

Se o PowerShell bloquear a ativação de scripts, uma alternativa para a sessão atual é:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Depois, tente ativar novamente:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3.2 Instalar dependências

Atualize o instalador:

```powershell
python -m pip install --upgrade pip
```

Instale as dependências:

```powershell
python -m pip install -r requirements.txt
```

## 4. Configurar variáveis de ambiente

O backend utiliza variáveis de ambiente acessadas diretamente por `os.getenv()`.

Os arquivos `.env.example` são modelos de referência. O código atual não carrega automaticamente esses arquivos.

Configure as variáveis no PowerShell antes de inicializar o banco e iniciar a API.

### 4.1 Caminho do banco

```powershell
$env:AUTOSTOCK_DB_PATH = "data/autostock.db"
```

O caminho relativo é resolvido a partir da pasta `backend`.

Se a variável não for configurada, o sistema utiliza:

```text
backend/data/autostock.db
```

### 4.2 Chave JWT

Gere uma chave aleatória:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Copie o resultado e configure:

```powershell
$env:AUTOSTOCK_JWT_SECRET = "COLE_A_CHAVE_GERADA_AQUI"
```

A chave precisa possuir pelo menos 32 bytes.

Ela é utilizada para assinar e validar os tokens de autenticação.

Importante:

- Não compartilhe essa chave.
- Não a envie ao GitHub.
- Mantenha o mesmo valor entre reinicializações.
- A substituição da chave invalida os tokens já emitidos.

### 4.3 Token de integração via webhook

Se for utilizar as integrações via webhook, gere outra chave independente:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Configure:

```powershell
$env:AUTOSTOCK_WEBHOOK_TOKEN = "COLE_OUTRA_CHAVE_GERADA_AQUI"
```

O token deve possuir pelo menos 32 bytes.

Não reutilize a chave JWT.

A autenticação das integrações utiliza o cabeçalho:

```http
X-Webhook-Token
```

A variável é necessária para utilizar os endpoints protegidos de webhook.

### 4.4 Configuração de CORS

A API aceita por padrão:

```text
http://localhost:5173
http://127.0.0.1:5173
```

Se o frontend utilizar outro endereço, configure:

```powershell
$env:AUTOSTOCK_CORS_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173"
```

Os endereços devem ser separados por vírgula.

## 5. Inicializar o banco de dados

Ainda na pasta `backend`, com o ambiente virtual ativado:

```powershell
python -m app.db.init_db
```

O comando:

1. Cria a pasta do banco, se necessário.
2. Executa o schema SQL.
3. Cria as tabelas e índices.
4. Configura as restrições e gatilhos.
5. Executa a verificação de integridade do SQLite.

Ao finalizar, deverá ser exibida uma mensagem semelhante a:

```text
Banco inicializado e validado: data/autostock.db
```

A inicialização utiliza `CREATE TABLE IF NOT EXISTS`, portanto não deve ser tratada como um procedimento de limpeza do banco.

Não apague o banco de dados de um ambiente que contenha informações importantes.

## 6. Criar o primeiro administrador

Depois de inicializar o banco, execute:

```powershell
python -m app.auth.bootstrap_admin
```

O terminal solicitará:

- Nome do administrador.
- E-mail.
- Senha.
- Confirmação da senha.

A senha precisa ter pelo menos 12 caracteres.

O script:

- Armazena a senha utilizando hash.
- Cria o usuário com papel ADMIN.
- Verifica se já existem usuários cadastrados.
- Impede a criação de outro primeiro administrador quando a tabela já contém usuários.

A senha não aparece durante a digitação.

Guarde as credenciais em local seguro.

## 7. Iniciar o backend

Na pasta `backend`, execute:

```powershell
uvicorn app.main:app --reload
```

A API estará disponível em:

```text
http://127.0.0.1:8000
```

Documentação interativa:

```text
http://127.0.0.1:8000/docs
```

### Verificar funcionamento

Abra outro terminal ou utilize o navegador:

```text
http://127.0.0.1:8000/health
```

A resposta esperada é semelhante a:

```json
{
  "status": "ok",
  "service": "autostock-api",
  "version": "0.1.0"
}
```

O endpoint confirma que a API está respondendo. Ele não substitui a validação de autenticação ou do banco de dados.

## 8. Configurar o frontend

Abra outro terminal PowerShell.

A partir da raiz do projeto:

```powershell
cd frontend
```

Instale as dependências:

```powershell
npm ci
```

Crie o arquivo de configuração local:

```powershell
Copy-Item .env.example .env.local
```

O arquivo `.env.example` contém:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Se a API estiver em outro endereço, ajuste o valor em `.env.local`.

Não coloque segredos de autenticação nessa variável.

## 9. Iniciar o frontend

Na pasta `frontend`, execute:

```powershell
npm run dev
```

A aplicação estará normalmente disponível em:

```text
http://localhost:5173
```

Mantenha os dois terminais abertos:

- Um executando o backend.
- Outro executando o frontend.

## 10. Validar a instalação

### Backend

Com o ambiente virtual ativado e dentro de `backend`:

```powershell
python -m pytest
```

### Frontend

Dentro de `frontend`:

```powershell
npm run lint
npm run build
```

### Verificações manuais

1. Acessar a aplicação pelo navegador.
2. Realizar login com o administrador criado.
3. Verificar a navegação.
4. Cadastrar um produto.
5. Registrar uma entrada de estoque.
6. Registrar uma saída de estoque.
7. Consultar o histórico.
8. Verificar os relatórios.
9. Consultar a área de previsões.

## 11. Problemas comuns

### Erro: AUTOSTOCK_JWT_SECRET não configurada

Configure a variável na mesma sessão PowerShell em que o backend será iniciado:

```powershell
$env:AUTOSTOCK_JWT_SECRET = "SUA_CHAVE_ALEATORIA"
```

### Erro: AUTOSTOCK_JWT_SECRET deve possuir pelo menos 32 bytes

Gere outra chave com:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

### Erro: banco de dados não encontrado

Verifique se está na pasta `backend` e execute:

```powershell
python -m app.db.init_db
```

### Erro: primeiro administrador não pode ser criado novamente

O script só cria o primeiro ADMIN quando a tabela `usuarios` está vazia.

Se já houver usuários, utilize as credenciais existentes.

Não exclua usuários ou o banco para contornar essa proteção.

### Erro de conexão entre frontend e backend

Verifique:

- Se o Uvicorn está em execução.
- Se `VITE_API_BASE_URL` aponta para o endereço correto.
- Se a origem do frontend está permitida em `AUTOSTOCK_CORS_ORIGINS`.

Depois de alterar variáveis `VITE_*`, reinicie o servidor Vite.

### Erro ao instalar dependências

Confira as versões:

```powershell
python --version
node --version
npm --version
```

Verifique também se o ambiente virtual Python está ativado.

## 12. Dados e limitações da versão

### Machine Learning

O módulo de previsão utiliza dados sintéticos.

As métricas registradas representam experimentos realizados nesse conjunto de dados e não garantem desempenho equivalente com vendas reais.

### Importações

A API backend possui recursos de importação CSV e Excel.

A interface de seleção de arquivos no frontend permanece demonstrativa nesta versão e não realiza o processamento real do arquivo.

### Banco de dados

O projeto utiliza SQLite para persistência local.

Cada instalação possui seu próprio banco, a menos que seja configurado explicitamente outro caminho compartilhado.

## 13. Segurança e boas práticas

- Não enviar arquivos `.env` reais ao GitHub.
- Não compartilhar chaves JWT ou tokens de webhook.
- Utilizar chaves diferentes para autenticação e integração.
- Não utilizar senhas fracas.
- Não apagar o banco de dados sem realizar backup.
- Não utilizar dados demonstrativos como evidência de desempenho comercial real.
- Utilizar HTTPS e configuração adequada antes de qualquer exposição pública da API.

## 14. Encerramento

Para encerrar os serviços:

- Utilize `Ctrl + C` no terminal do backend.
- Utilize `Ctrl + C` no terminal do frontend.

O banco SQLite permanece armazenado localmente em `backend/data/`, salvo se outro caminho tiver sido configurado.
