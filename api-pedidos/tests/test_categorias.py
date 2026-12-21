def test_listar_categorias(client):
    resposta = client.get("/v1/categorias")
    assert resposta.status_code == 200
    assert len(resposta.json()) == 6


def test_requisicao_sem_token(client):
    resposta = client.get("/v1/categorias", headers={"Authorization": ""})
    assert resposta.status_code == 401
    assert resposta.json()["error"]["code"] == "UNAUTHORIZED"
