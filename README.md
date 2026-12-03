# Raiz Digital

Plataforma web para aproximar produtores da agricultura familiar do Piauí e consumidores. O produtor publica seus produtos, e o consumidor consulta a vitrine e entra em contato diretamente pelo WhatsApp.

O sistema não processa pagamentos. Preço, quantidade, retirada e entrega são negociados diretamente entre produtor e consumidor.

## Funcionalidades

- Vitrine pública com pesquisa e paginação;
- detalhes do produto e contato pelo WhatsApp;
- cadastro e autenticação de produtores com JWT;
- perfil do produtor com edição dos próprios dados;
- cadastro, edição e exclusão de produtos;
- até três imagens por produto;
- autocomplete com os 224 municípios oficiais do Piauí;
- confirmação recorrente de disponibilidade por sete dias;
- remoção automática de produtos expirados;
- painel administrativo para gerenciar produtores e produtos;
- exclusão segura das imagens associadas a produtos removidos;
- encerramento da sessão após período de inatividade.

## Tecnologias

### Frontend

- HTML5
- CSS3
- Bootstrap 5
- JavaScript
- Fetch API

### Backend

- Python
- Flask
- PostgreSQL
- Psycopg2
- PyJWT
- Werkzeug

## Estrutura

```text
raiz_digital_frontend/   páginas, estilos, scripts e dados locais
raiz_digital_backend/    API Flask, autenticação e rotinas administrativas
  migrations/            migrações incrementais do PostgreSQL
  uploads/               imagens enviadas em tempo de execução
```

## Configuração do backend

### 1. Crie o ambiente virtual

```bash
python -m venv .venv
```

No Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

No Linux ou macOS:

```bash
source .venv/bin/activate
```

### 2. Instale as dependências

```bash
pip install -r raiz_digital_backend/requirements.txt
```

### 3. Configure as variáveis de ambiente

Copie `raiz_digital_backend/.env.example` para `raiz_digital_backend/.env` e informe as credenciais do PostgreSQL e uma chave JWT segura.

### 4. Crie o banco e execute as migrações

Com o PostgreSQL disponível e o `.env` configurado:

```bash
cd raiz_digital_backend
python migrate.py
python backfill_cidades.py
```

### 5. Inicie a API

```bash
python app.py
```

A API ficará disponível em `http://127.0.0.1:5000`.

## Executando o frontend

Sirva a pasta `raiz_digital_frontend` com um servidor HTTP local. Exemplo:

```bash
python -m http.server 5500 --directory raiz_digital_frontend
```

Depois acesse `http://127.0.0.1:5500`.

Não abra as páginas diretamente com `file://`, pois algumas funcionalidades dependem de requisições HTTP.

## Administrador

O cadastro público sempre cria produtores comuns. Para promover uma conta existente:

```bash
cd raiz_digital_backend
python definir_admin.py email@exemplo.com
```

## Manutenção de produtos expirados

Execute diariamente no servidor:

```bash
cd raiz_digital_backend
python manutencao_produtos.py
```

A rotina remove produtos sem confirmação por mais de sete dias e também apaga suas imagens da pasta de uploads.

## Segurança

- Nunca versione o arquivo `.env`;
- use uma `JWT_SECRET` aleatória com pelo menos 32 bytes;
- use HTTPS em produção;
- mantenha o PostgreSQL inacessível pela internet pública;
- restrinja CORS ao domínio oficial antes da publicação em produção;
- altere senhas de exemplo antes de implantar.

## Licença

Este projeto ainda não possui uma licença de uso definida.
