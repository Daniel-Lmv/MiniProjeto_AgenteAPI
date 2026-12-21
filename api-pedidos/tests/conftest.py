import os
import secrets

os.environ.setdefault("API_TOKEN", secrets.token_hex(16))
os.environ.setdefault("RATE_LIMIT_PER_MINUTE", "100000")

import pytest
from fastapi.testclient import TestClient

from app import store
from app.main import app


@pytest.fixture
def client():
    store.reiniciar()
    with TestClient(app) as cliente_http:
        cliente_http.headers["Authorization"] = f"Bearer {os.environ['API_TOKEN']}"
        yield cliente_http


@pytest.fixture
def cliente(client):
    return client.post("/v1/clientes", json={"nome": "Ana", "email": "ana@exemplo.com"}).json()


@pytest.fixture
def produto(client):
    dados = {"nome": "Caderno", "categoria": "papelaria", "preco": 19.9}
    return client.post("/v1/produtos", json=dados).json()


@pytest.fixture
def pedido(client, cliente, produto):
    dados = {"cliente_id": cliente["id"],
             "itens": [{"produto_id": produto["id"], "quantidade": 2}]}
    return client.post("/v1/pedidos", json=dados).json()
