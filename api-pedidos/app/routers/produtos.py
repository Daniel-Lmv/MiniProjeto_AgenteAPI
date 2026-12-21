from fastapi import APIRouter, Header, Query, Request
from fastapi.responses import JSONResponse, Response

from app import store
from app.respostas import com_etag, idempotente, pagina
from app.schemas import PaginaProdutos, PrecoOut, ProdutoIn, ProdutoOut, ProdutoPatch

router = APIRouter(prefix="/v1/produtos", tags=["produtos"])

REMOCAO_ROTA_PRECO = "Wed, 30 Jun 2027 23:59:59 GMT"


def _nao_encontrado() -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": "Produto não encontrado"})


@router.post("", summary="Cria um produto", response_model=ProdutoOut, status_code=201)
async def criar(dados: ProdutoIn, idempotency_key: str | None = Header(default=None)):
    def _criar():
        produto = {"id": store.proximo_id("produtos"), **dados.model_dump()}
        store.produtos[produto["id"]] = produto
        return 201, produto, {"Location": f"/v1/produtos/{produto['id']}"}

    return idempotente("produtos", idempotency_key, dados.model_dump(), _criar)


@router.get("", summary="Lista os produtos", response_model=PaginaProdutos)
async def listar(limit: int = Query(default=20, ge=1, le=100),
                 offset: int = Query(default=0, ge=0)):
    itens = sorted(store.produtos.values(), key=lambda p: p["id"])
    return pagina(itens, limit, offset)


@router.get("/buscar", summary="Busca produtos pelo nome", response_model=PaginaProdutos)
async def buscar_por_nome(nome: str = Query(min_length=1, max_length=120),
                          limit: int = Query(default=20, ge=1, le=100),
                          offset: int = Query(default=0, ge=0)):
    termo = nome.lower()
    itens = sorted((p for p in store.produtos.values() if termo in p["nome"].lower()),
                   key=lambda p: p["id"])
    return pagina(itens, limit, offset)


@router.get("/{produto_id}", summary="Busca um produto", response_model=ProdutoOut)
async def buscar(produto_id: int, request: Request):
    produto = store.produtos.get(produto_id)
    if produto is None:
        return _nao_encontrado()
    return com_etag(request, produto)


@router.put("/{produto_id}", summary="Substitui um produto", response_model=ProdutoOut)
async def substituir(produto_id: int, dados: ProdutoIn):
    produto = store.produtos.get(produto_id)
    if produto is None:
        return _nao_encontrado()
    produto.update(dados.model_dump())
    return produto


@router.patch("/{produto_id}", summary="Atualiza parte de um produto", response_model=ProdutoOut)
async def atualizar(produto_id: int, dados: ProdutoPatch):
    produto = store.produtos.get(produto_id)
    if produto is None:
        return _nao_encontrado()
    produto.update(dados.model_dump(exclude_unset=True))
    return produto


@router.delete("/{produto_id}", summary="Remove um produto", status_code=204)
async def remover(produto_id: int):
    if produto_id not in store.produtos:
        return _nao_encontrado()
    del store.produtos[produto_id]
    return Response(status_code=204)


@router.get("/{produto_id}/preco", summary="Consulta o preço de um produto",
            response_model=PrecoOut, deprecated=True)
async def preco(produto_id: int, request: Request):
    produto = store.produtos.get(produto_id)
    if produto is None:
        return _nao_encontrado()
    return com_etag(request, {"produto_id": produto_id, "preco": produto["preco"]},
                    headers={"Deprecation": "true", "Sunset": REMOCAO_ROTA_PRECO})
