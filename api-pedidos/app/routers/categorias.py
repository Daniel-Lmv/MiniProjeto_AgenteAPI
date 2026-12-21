from fastapi import APIRouter

from app import store
from app.schemas import CategoriaOut

router = APIRouter(prefix="/v1/categorias", tags=["categorias"])


@router.get("", summary="Lista as categorias de produto", response_model=list[CategoriaOut])
async def listar():
    return store.CATEGORIAS
