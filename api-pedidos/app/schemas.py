"""Modelos de entrada e de saída."""
from pydantic import BaseModel, Field


class ClienteIn(BaseModel):
    nome: str = Field(min_length=1, max_length=120)
    email: str = Field(min_length=3, max_length=254, pattern=r"^[^@\s]+@[^@\s]+$")
    telefone: str | None = Field(default=None, max_length=20)


class ClientePatch(BaseModel):
    nome: str | None = Field(default=None, min_length=1, max_length=120)
    email: str | None = Field(default=None, min_length=3, max_length=254,
                              pattern=r"^[^@\s]+@[^@\s]+$")
    telefone: str | None = Field(default=None, max_length=20)


class ClienteOut(BaseModel):
    id: int
    nome: str
    email: str
    telefone: str | None
    data_cadastro: str


class ProdutoIn(BaseModel):
    nome: str = Field(min_length=1, max_length=120)
    categoria: str = Field(min_length=1, max_length=40)
    preco: float = Field(gt=0, le=1_000_000)
    descricao: str | None = Field(default=None, max_length=500)


class ProdutoPatch(BaseModel):
    nome: str | None = Field(default=None, min_length=1, max_length=120)
    categoria: str | None = Field(default=None, min_length=1, max_length=40)
    preco: float | None = Field(default=None, gt=0, le=1_000_000)
    descricao: str | None = Field(default=None, max_length=500)


class ProdutoOut(BaseModel):
    id: int
    nome: str
    categoria: str
    preco: float
    descricao: str | None


class PaginaProdutos(BaseModel):
    items: list[ProdutoOut]
    total: int
    limit: int
    offset: int


class PrecoOut(BaseModel):
    produto_id: int
    preco: float


class ItemIn(BaseModel):
    produto_id: int = Field(gt=0)
    quantidade: int = Field(gt=0, le=1000)


class PedidoIn(BaseModel):
    cliente_id: int = Field(gt=0)
    itens: list[ItemIn] = Field(min_length=1, max_length=50)
    observacao: str | None = Field(default=None, max_length=300)


class ItemOut(BaseModel):
    produto_id: int
    quantidade: int
    preco_unitario_centavos: int


class PedidoOut(BaseModel):
    id: int
    cliente_id: int
    itens: list[ItemOut]
    total_centavos: int
    status: str
    observacao: str | None
    data_criacao: str


class PaginaPedidos(BaseModel):
    items: list[PedidoOut]
    total: int
    limit: int
    offset: int


class CategoriaOut(BaseModel):
    id: int
    nome: str
