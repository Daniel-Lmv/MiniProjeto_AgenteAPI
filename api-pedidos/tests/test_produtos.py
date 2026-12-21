def test_criar_produto(client):
    dados = {"nome": "Caneta", "categoria": "papelaria", "preco": 3.5}
    resposta = client.post("/v1/produtos", json=dados)
    assert resposta.status_code == 201
    assert resposta.headers["Location"] == "/v1/produtos/1"


def test_criar_produto_com_preco_invalido(client):
    dados = {"nome": "Caneta", "categoria": "papelaria", "preco": -1}
    resposta = client.post("/v1/produtos", json=dados)
    assert resposta.status_code == 422
    assert resposta.json()["error"]["details"][0]["field"] == "preco"


def test_listar_produtos(client, produto):
    resposta = client.get("/v1/produtos?limit=10")
    assert resposta.status_code == 200
    assert resposta.json()["total"] == 1
    assert resposta.json()["limit"] == 10


def test_buscar_por_nome(client, produto):
    resposta = client.get("/v1/produtos/buscar?nome=cad")
    assert resposta.status_code == 200
    assert resposta.json()["items"][0]["id"] == produto["id"]


def test_buscar_produto(client, produto):
    resposta = client.get(f"/v1/produtos/{produto['id']}")
    assert resposta.status_code == 200
    assert "ETag" in resposta.headers


def test_substituir_produto(client, produto):
    dados = {"nome": "Caderno grande", "categoria": "papelaria", "preco": 24.9}
    resposta = client.put(f"/v1/produtos/{produto['id']}", json=dados)
    assert resposta.status_code == 200
    assert resposta.json()["nome"] == "Caderno grande"


def test_atualizar_produto(client, produto):
    resposta = client.patch(f"/v1/produtos/{produto['id']}", json={"preco": 21.0})
    assert resposta.status_code == 200
    assert resposta.json()["preco"] == 21.0


def test_remover_produto(client, produto):
    assert client.delete(f"/v1/produtos/{produto['id']}").status_code == 204
    assert client.get(f"/v1/produtos/{produto['id']}").status_code == 404


def test_consultar_preco(client, produto):
    resposta = client.get(f"/v1/produtos/{produto['id']}/preco")
    assert resposta.status_code == 200
    assert resposta.json()["preco"] == produto["preco"]
