"""Funções auxiliares para montar respostas."""
import hashlib
import json

from fastapi import Request
from fastapi.responses import JSONResponse, Response

from app import store
from app.errors import ErroAPI


def pagina(itens: list, limit: int, offset: int) -> dict:
    return {"items": itens[offset:offset + limit], "total": len(itens),
            "limit": limit, "offset": offset}


def com_etag(request: Request, recurso: dict, headers: dict | None = None) -> Response:
    marca = hashlib.sha1(json.dumps(recurso, sort_keys=True).encode()).hexdigest()[:16]
    etag = f'"{marca}"'
    cabecalhos = {"ETag": etag, **(headers or {})}
    if request.headers.get("if-none-match") == etag:
        return Response(status_code=304, headers=cabecalhos)
    return JSONResponse(content=recurso, headers=cabecalhos)


def idempotente(rota: str, chave: str | None, corpo: dict, criar) -> JSONResponse:
    """Executa `criar` uma única vez para cada chave de idempotência."""
    if chave is None:
        status, conteudo, cabecalhos = criar()
        return JSONResponse(status_code=status, content=conteudo, headers=cabecalhos)
    marca = hashlib.sha256(json.dumps(corpo, sort_keys=True).encode()).hexdigest()
    registro = store.idempotencia.get((rota, chave))
    if registro is not None:
        if registro[0] != marca:
            raise ErroAPI(409, "IDEMPOTENCY_CONFLICT",
                          "A chave de idempotência já foi usada com outro corpo.")
        _, status, conteudo, cabecalhos = registro
        return JSONResponse(status_code=status, content=conteudo, headers=cabecalhos)
    status, conteudo, cabecalhos = criar()
    store.idempotencia[(rota, chave)] = (marca, status, conteudo, cabecalhos)
    return JSONResponse(status_code=status, content=conteudo, headers=cabecalhos)
