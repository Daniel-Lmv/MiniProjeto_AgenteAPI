# API de Pedidos

API da Metrópole Sistemas para cadastro de clientes e produtos e registro de pedidos.
O estado é mantido em memória e é perdido quando o processo termina.

## Instalação

Requer Python 3.11 ou superior.

```
pip install -r requirements.txt
```

## Execução

```
export API_TOKEN=<token>
uvicorn app.main:app
```

A documentação interativa fica em `/docs`, e a especificação em `/openapi.json`.

## Variáveis de ambiente

| Variável | Obrigatória | Padrão | Descrição |
|---|---|---|---|
| `API_TOKEN` | sim | não tem | Token aceito no cabeçalho `Authorization: Bearer <token>` |
| `RATE_LIMIT_PER_MINUTE` | não | `60` | Requisições por token em cada minuto |
| `WEBHOOK_SECRET` | não | valor de desenvolvimento | Segredo usado para assinar notificações de cancelamento |

## Endpoints

| Método | Caminho | Descrição |
|---|---|---|
| GET | `/health` | Verifica se a API está no ar |
| POST | `/v1/clientes` | Cria um cliente |
| GET | `/v1/clientes` | Lista os clientes |
| GET | `/v1/clientes/{cliente_id}` | Busca um cliente |
| PUT | `/v1/clientes/{cliente_id}` | Substitui um cliente |
| PATCH | `/v1/clientes/{cliente_id}` | Atualiza parte de um cliente |
| DELETE | `/v1/clientes/{cliente_id}` | Remove um cliente |
| GET | `/v1/clientes/{cliente_id}/pedidos` | Lista os pedidos de um cliente |
| POST | `/v1/produtos` | Cria um produto |
| GET | `/v1/produtos` | Lista os produtos |
| GET | `/v1/produtos/buscar` | Busca produtos pelo nome |
| GET | `/v1/produtos/{produto_id}` | Busca um produto |
| PUT | `/v1/produtos/{produto_id}` | Substitui um produto |
| PATCH | `/v1/produtos/{produto_id}` | Atualiza parte de um produto |
| DELETE | `/v1/produtos/{produto_id}` | Remove um produto |
| GET | `/v1/produtos/{produto_id}/preco` | Consulta o preço de um produto |
| POST | `/v1/pedidos` | Cria um pedido |
| GET | `/v1/pedidos` | Lista os pedidos |
| GET | `/v1/pedidos/{pedido_id}` | Busca um pedido |
| DELETE | `/v1/pedidos/{pedido_id}` | Remove um pedido |
| POST | `/v1/pedidos/{pedido_id}/cancelamento` | Cancela um pedido |
| GET | `/v1/categorias` | Lista as categorias de produto |

## Regras de negócio

- **Campos únicos:** o `email` de um cliente é único.
- **Recursos imutáveis:** um pedido é imutável depois de criado. Não há rotas PUT nem PATCH
  para pedidos.
- **Ações:** `POST /v1/pedidos/{pedido_id}/cancelamento` cancela um pedido. A ação não cria
  recurso e devolve o pedido cancelado.
- **Coleções de domínio fixo:** `categorias` é uma coleção de domínio fixo, com seis elementos,
  somente de leitura e devolvida sem paginação.

## Testes

```
pip install -r requirements-dev.txt
pytest
```
