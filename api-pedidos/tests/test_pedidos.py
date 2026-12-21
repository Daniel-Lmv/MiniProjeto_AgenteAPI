def test_criar_pedido(client, cliente, produto):
    dados = {"cliente_id": cliente["id"],
             "itens": [{"produto_id": produto["id"], "quantidade": 3}]}
    resposta = client.post("/v1/pedidos", json=dados)
    assert resposta.status_code == 201
    assert resposta.json()["total_centavos"] == 5970
    assert resposta.headers["Location"] == "/v1/pedidos/1"


def test_criar_pedido_com_chave_de_idempotencia(client, cliente, produto):
    dados = {"cliente_id": cliente["id"],
             "itens": [{"produto_id": produto["id"], "quantidade": 1}]}
    cabecalhos = {"Idempotency-Key": "abc-123"}
    primeira = client.post("/v1/pedidos", json=dados, headers=cabecalhos)
    segunda = client.post("/v1/pedidos", json=dados, headers=cabecalhos)
    assert primeira.json()["id"] == segunda.json()["id"]
    assert client.get("/v1/pedidos").json()["total"] == 1


def test_listar_pedidos(client, pedido):
    resposta = client.get("/v1/pedidos")
    assert resposta.status_code == 200
    assert resposta.json()["items"][0]["id"] == pedido["id"]


def test_buscar_pedido(client, pedido):
    resposta = client.get(f"/v1/pedidos/{pedido['id']}")
    assert resposta.status_code == 200
    assert resposta.json()["status"] == "aberto"


def test_remover_pedido(client, pedido):
    assert client.delete(f"/v1/pedidos/{pedido['id']}").status_code == 204
    assert client.get(f"/v1/pedidos/{pedido['id']}").status_code == 404


def test_cancelar_pedido(client, pedido):
    resposta = client.post(f"/v1/pedidos/{pedido['id']}/cancelamento")
    assert resposta.status_code == 200
    assert resposta.json()["status"] == "cancelado"
    assert client.get("/v1/pedidos").json()["total"] == 1
