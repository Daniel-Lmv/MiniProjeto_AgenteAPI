"""Envelope de erro e tratadores de exceção."""
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

_CODIGOS = {
    401: ("UNAUTHORIZED", "Token ausente ou inválido."),
    404: ("RESOURCE_NOT_FOUND", "Recurso não encontrado."),
    405: ("METHOD_NOT_ALLOWED", "Método não suportado por esta rota."),
    409: ("CONFLICT", "A requisição conflita com o estado atual."),
}


class ErroAPI(Exception):
    def __init__(self, status: int, code: str, message: str):
        self.status = status
        self.code = code
        self.message = message


def envelope(status: int, code: str, message: str, details=None, headers=None) -> JSONResponse:
    corpo = {"error": {"code": code, "message": message, "details": details or []}}
    return JSONResponse(status_code=status, content=corpo, headers=headers)


def registrar(app: FastAPI) -> None:
    @app.exception_handler(ErroAPI)
    async def erro_api(request: Request, exc: ErroAPI):
        return envelope(exc.status, exc.code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def erro_validacao(request: Request, exc: RequestValidationError):
        detalhes = [{"field": str(e["loc"][-1]), "issue": e["msg"]} for e in exc.errors()]
        return envelope(422, "VALIDATION_ERROR", "A requisição contém campos inválidos.", detalhes)

    @app.exception_handler(StarletteHTTPException)
    async def erro_http(request: Request, exc: StarletteHTTPException):
        code, message = _CODIGOS.get(exc.status_code, ("INTERNAL_ERROR", "Erro interno."))
        return envelope(exc.status_code, code, message)

    @app.exception_handler(Exception)
    async def erro_inesperado(request: Request, exc: Exception):
        return envelope(500, "INTERNAL_ERROR", "Erro interno.")
