from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import obter_sessao
from app.esquemas.categorias import CategoriaSaida
from app.modelos import Categoria

rotas = APIRouter(prefix="/categorias", tags=["categorias"])


@rotas.get("", response_model=list[CategoriaSaida])
def listar(sessao: Annotated[Session, Depends(obter_sessao)]):
    return sessao.scalars(select(Categoria).order_by(Categoria.ordem)).all()
