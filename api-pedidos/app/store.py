"""Estado da aplicação, mantido em memória."""
from itertools import count

clientes: dict[int, dict] = {}
produtos: dict[int, dict] = {}
pedidos: dict[int, dict] = {}
idempotencia: dict[tuple[str, str], tuple] = {}
notificacoes: list[dict] = []

CATEGORIAS = [
    {"id": 1, "nome": "papelaria"},
    {"id": 2, "nome": "informatica"},
    {"id": 3, "nome": "escritorio"},
    {"id": 4, "nome": "limpeza"},
    {"id": 5, "nome": "copa"},
    {"id": 6, "nome": "embalagens"},
]

_sequencias = {"clientes": count(1), "produtos": count(1), "pedidos": count(1)}


def proximo_id(recurso: str) -> int:
    return next(_sequencias[recurso])


def reiniciar() -> None:
    clientes.clear()
    produtos.clear()
    pedidos.clear()
    idempotencia.clear()
    notificacoes.clear()
    for nome in _sequencias:
        _sequencias[nome] = count(1)
