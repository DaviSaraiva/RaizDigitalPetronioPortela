# Raiz Digital

Plataforma web desenvolvida para fortalecer a agricultura familiar no Piauí, conectando pequenos produtores rurais diretamente aos consumidores finais.

## Sobre o projeto

O Raiz Digital funciona como uma vitrine digital de produtos da agricultura familiar. O produtor cadastra seus produtos, e o consumidor pode visualizar as informações e entrar em contato diretamente pelo WhatsApp.

## Funcionalidades

- Cadastro de produtos
- Upload de imagem do produto
- Vitrine digital
- Busca por produtos
- Página de detalhes do produto
- Contato via WhatsApp
- Layout responsivo

## Tecnologias utilizadas

### Frontend
- HTML
- CSS
- Bootstrap
- JavaScript

### Backend
- Python
- Flask

### Banco de dados
- PostgreSQL

## Atualização do banco

Antes de iniciar a versão com múltiplas fotos, execute na pasta do backend:

```text
python migrate.py
```

Essa migração preserva a foto já cadastrada e habilita até três imagens por produto.

## Arquitetura

```text
Frontend
HTML, CSS, Bootstrap e JavaScript
        ↓
Backend
Python com Flask
        ↓
Banco de Dados
PostgreSQL
