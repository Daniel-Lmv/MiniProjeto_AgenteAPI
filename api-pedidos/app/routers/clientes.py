from datetime import datetime

from fastapi import APIRouter, Header, Query, Request
from fastapi.responses import Response

from app import store
from app.errors import ErroAPI
from app.respostas import com_etag, idempotente, pagina
from app.schemas import ClienteIn, ClienteOut, ClientePatch, PaginaPedidos

router = APIRouter(prefix="/v1/clientes", tags=["clientes"])


def _buscar(cliente_id: int) -> dict:
    cliente = store.clientes.get(cliente_id)
    if cliente is None:
        raise ErroAPI(404, "RESOURCE_NOT_FOUND", "Cliente não encontrado.")
    return cliente


def _exigir_email_livre(email: str, ignorar: int | None = None) -> None:
    for cliente in store.clientes.values():
        if cliente["email"] == email and cliente["id"] != ignorar:
            raise ErroAPI(409, "CONFLICT", "Já existe um cliente com este e-mail.")


@router.post("", summary="Cria um cliente", response_model=ClienteOut)
async def criar(dados: ClienteIn, idempotency_key: str | None = Header(default=None)):
    def _criar():
        _exigir_email_livre(dados.email)
        cliente = {"id": store.proximo_id("clientes"), **dados.model_dump(),
                   "data_cadastro": datetime.now().isoformat(timespec="seconds")}
        store.clientes[cliente["id"]] = cliente
        return 200, cliente, {}

    return idempotente("clientes", idempotency_key, dados.model_dump(), _criar)


@router.get("", summary="Lista os clientes", response_model=list[ClienteOut])
async def listar():
    return sorted(store.clientes.values(), key=lambda c: c["id"])


@router.get("/{cliente_id}", summary="Busca um cliente", response_model=ClienteOut)
async def buscar(cliente_id: int, request: Request):
    return com_etag(request, _buscar(cliente_id))


@router.put("/{cliente_id}", summary="Substitui um cliente", response_model=ClienteOut)
async def substituir(cliente_id: int, dados: ClienteIn):
    cliente = _buscar(cliente_id)
    _exigir_email_livre(dados.email, ignorar=cliente_id)
    cliente.update(dados.model_dump())
    return cliente


@router.patch("/{cliente_id}", summary="Atualiza parte de um cliente", response_model=ClienteOut)
async def atualizar(cliente_id: int, dados: ClientePatch):
    cliente = _buscar(cliente_id)
    mudancas = dados.model_dump(exclude_unset=True)
    if "email" in mudancas:
        _exigir_email_livre(mudancas["email"], ignorar=cliente_id)
    cliente.update(mudancas)
    return cliente


@router.delete("/{cliente_id}", summary="Remove um cliente", status_code=204)
async def remover(cliente_id: int):
    _buscar(cliente_id)
    del store.clientes[cliente_id]
    return Response(status_code=204)


@router.get("/{cliente_id}/pedidos", summary="Lista os pedidos de um cliente",
            response_model=PaginaPedidos)
async def pedidos_do_cliente(cliente_id: int,
                             limit: int = Query(default=20, ge=1, le=100),
                             offset: int = Query(default=0, ge=0)):
    _buscar(cliente_id)
    itens = sorted((p for p in store.pedidos.values() if p["cliente_id"] == cliente_id),
                   key=lambda p: p["id"])
    return pagina(itens, limit, offset)
