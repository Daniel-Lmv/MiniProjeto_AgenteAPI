# Registro de alterações

## 1.1.0 - 2026-11-20

- Rota `GET /v1/produtos/buscar` para busca de produtos pelo nome.
- Rota `GET /v1/produtos/{produto_id}/preco` marcada como depreciada.
- Limite de requisições por token, configurável por `RATE_LIMIT_PER_MINUTE`.

## 1.0.0 - 2026-09-02

- Primeira versão, com clientes, produtos, pedidos e categorias.
