def test_criar_cliente(client):
    resposta = client.post("/v1/clientes", json={"nome": "Bia", "email": "bia@exemplo.com"})
    corpo = resposta.json()
    assert corpo["id"] == 1
    assert corpo["telefone"] is None


def test_email_duplicado(client, cliente):
    resposta = client.post("/v1/clientes", json={"nome": "Outra", "email": cliente["email"]})
    assert resposta.status_code == 409
    assert resposta.json()["error"]["code"] == "CONFLICT"


def test_listar_clientes(client, cliente):
    resposta = client.get("/v1/clientes")
    assert resposta.status_code == 200
    assert resposta.json()[0]["id"] == cliente["id"]


def test_buscar_cliente(client, cliente):
    resposta = client.get(f"/v1/clientes/{cliente['id']}")
    assert resposta.status_code == 200
    assert resposta.json()["email"] == cliente["email"]


def test_buscar_cliente_inexistente(client):
    resposta = client.get("/v1/clientes/999")
    assert resposta.status_code == 404
    assert resposta.json()["error"]["code"] == "RESOURCE_NOT_FOUND"


def test_substituir_cliente(client, cliente):
    dados = {"nome": "Ana Maria", "email": "ana@exemplo.com", "telefone": "84999990000"}
    resposta = client.put(f"/v1/clientes/{cliente['id']}", json=dados)
    assert resposta.status_code == 200
    assert resposta.json()["nome"] == "Ana Maria"


def test_atualizar_cliente(client, cliente):
    resposta = client.patch(f"/v1/clientes/{cliente['id']}", json={"telefone": "84988887777"})
    assert resposta.status_code == 200
    assert resposta.json()["telefone"] == "84988887777"


def test_remover_cliente(client, cliente):
    assert client.delete(f"/v1/clientes/{cliente['id']}").status_code == 204
    assert client.delete(f"/v1/clientes/{cliente['id']}").status_code == 404


def test_pedidos_do_cliente(client, pedido):
    resposta = client.get(f"/v1/clientes/{pedido['cliente_id']}/pedidos")
    assert resposta.status_code == 200
    assert resposta.json()["total"] == 1
