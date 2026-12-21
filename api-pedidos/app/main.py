import logging
import secrets
import time
import uuid

from fastapi import FastAPI, Request

from app import config
from app.errors import envelope, registrar
from app.routers import categorias, clientes, pedidos, produtos

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
logger = logging.getLogger("api")

app = FastAPI(title="API de Pedidos", version="1.1.0", redoc_url=None,
              swagger_ui_oauth2_redirect_url=None)
registrar(app)

ROTAS_DE_INFRAESTRUTURA = {"/health", "/docs", "/openapi.json"}
_janelas: dict[str, tuple[int, int]] = {}


def _consumir_limite(token: str) -> tuple[int, int]:
    """Devolve as requisições restantes no minuto atual e os segundos até o próximo."""
    agora = time.time()
    minuto = int(agora // 60)
    inicio, usadas = _janelas.get(token, (minuto, 0))
    if inicio != minuto:
        usadas = 0
    usadas += 1
    _janelas[token] = (minuto, usadas)
    return config.RATE_LIMIT_PER_MINUTE - usadas, max(1, 60 - int(agora % 60))


@app.middleware("http")
async def controle(request: Request, call_next):
    inicio = time.perf_counter()
    caminho = request.url.path
    cabecalhos = {
        "X-Request-Id": request.headers.get("x-request-id") or uuid.uuid4().hex,
        "X-Content-Type-Options": "nosniff",
    }
    if caminho in ROTAS_DE_INFRAESTRUTURA:
        resposta = await call_next(request)
    else:
        cabecalhos["Cache-Control"] = "no-store"
        esperado = f"Bearer {config.API_TOKEN}"
        recebido = request.headers.get("authorization", "")
        if not secrets.compare_digest(recebido.encode(), esperado.encode()):
            resposta = envelope(401, "UNAUTHORIZED", "Token ausente ou inválido.")
        else:
            restantes, espera = _consumir_limite(recebido)
            cabecalhos["X-RateLimit-Limit"] = str(config.RATE_LIMIT_PER_MINUTE)
            cabecalhos["X-RateLimit-Remaining"] = str(max(restantes, 0))
            if restantes < 0:
                resposta = envelope(429, "RATE_LIMIT_EXCEEDED", "Limite de requisições excedido.",
                                    headers={"Retry-After": str(espera)})
            else:
                try:
                    resposta = await call_next(request)
                except Exception:
                    logger.exception("erro inesperado")
                    resposta = envelope(500, "INTERNAL_ERROR", "Erro interno.")
    for nome, valor in cabecalhos.items():
        resposta.headers[nome] = valor
    duracao = (time.perf_counter() - inicio) * 1000
    logger.info("%s %s %s %.1fms", request.method, caminho, resposta.status_code, duracao)
    return resposta


@app.get("/health", summary="Verifica se a API está no ar")
async def health():
    return {"status": "ok"}


app.include_router(clientes.router)
app.include_router(produtos.router)
app.include_router(pedidos.router)
app.include_router(categorias.router)
