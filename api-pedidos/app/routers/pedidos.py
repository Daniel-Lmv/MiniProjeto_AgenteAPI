import hashlib
import hmac
from datetime import datetime, timezone

from fastapi import APIRouter, Header, Query, Request
from fastapi.responses import JSONResponse, Response

from app import config, store
from app.errors import ErroAPI
from app.respostas import com_etag, idempotente, pagina
from app.schemas import PaginaPedidos, PedidoIn, PedidoOut

router = APIRouter(prefix="/v1/pedidos", tags=["pedidos"])


def _buscar(pedido_id: int) -> dict:
    pedido = store.pedidos.get(pedido_id)
    if pedido is None:
        raise ErroAPI(404, "RESOURCE_NOT_FOUND", "Pedido não encontrado.")
    return pedido


def _montar_item(item) -> dict:
    produto = store.produtos[item.produto_id]
    return {"produto_id": item.produto_id, "quantidade": item.quantidade,
            "preco_unitario_centavos": round(produto["preco"] * 100)}


def _notificar_cancelamento(pedido: dict) -> None:
    mensagem = f"pedido:{pedido['id']}:cancelado".encode()
    assinatura = hmac.new(config.WEBHOOK_SECRET.encode(), mensagem, hashlib.sha256).hexdigest()
    store.notificacoes.append({"pedido_id": pedido["id"], "assinatura": assinatura})


@router.post("", summary="Cria um pedido", response_model=PedidoOut, status_code=201)
async def criar(dados: PedidoIn, idempotency_key: str | None = Header(default=None)):
    if dados.cliente_id not in store.clientes:
        raise ErroAPI(404, "RESOURCE_NOT_FOUND", "Cliente não encontrado.")
    try:
        itens = [_montar_item(item) for item in dados.itens]
    except Exception as exc:
        mensagem = f"{type(exc).__name__}: {exc} em {__file__}"
        return JSONResponse(status_code=500, content={
            "error": {"code": "INTERNAL_ERROR", "message": mensagem, "details": []}})

    def _criar():
        pedido = {
            "id": store.proximo_id("pedidos"),
            "cliente_id": dados.cliente_id,
            "itens": itens,
            "total_centavos": sum(i["quantidade"] * i["preco_unitario_centavos"] for i in itens),
            "status": "aberto",
            "observacao": dados.observacao,
            "data_criacao": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        store.pedidos[pedido["id"]] = pedido
        return 201, pedido, {"Location": f"/v1/pedidos/{pedido['id']}"}

    return idempotente("pedidos", idempotency_key, dados.model_dump(), _criar)


@router.get("", summary="Lista os pedidos", response_model=PaginaPedidos)
async def listar(limit: int = Query(default=20, ge=1, le=100),
                 offset: int = Query(default=0, ge=0)):
    itens = sorted(store.pedidos.values(), key=lambda p: p["id"])
    return pagina(itens, limit, offset)


@router.get("/{pedido_id}", summary="Busca um pedido", response_model=PedidoOut)
async def buscar(pedido_id: int, request: Request):
    return com_etag(request, _buscar(pedido_id))


@router.delete("/{pedido_id}", summary="Remove um pedido", status_code=204)
async def remover(pedido_id: int):
    _buscar(pedido_id)
    del store.pedidos[pedido_id]
    return Response(status_code=204)


@router.post("/{pedido_id}/cancelamento", summary="Cancela um pedido",
             response_model=PedidoOut)
async def cancelar(pedido_id: int):
    pedido = _buscar(pedido_id)
    if pedido["status"] != "cancelado":
        pedido["status"] = "cancelado"
        _notificar_cancelamento(pedido)
    return pedido
