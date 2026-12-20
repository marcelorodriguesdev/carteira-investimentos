from fastapi import APIRouter

from app.esquemas.categorias import CategoriaSaida, MetaEntrada
from app.rotas.comum import Sessao
from app.servicos import categorias

rotas = APIRouter(prefix="/categorias", tags=["categorias"])


@rotas.get("", response_model=list[CategoriaSaida])
def listar(sessao: Sessao):
    return categorias.listar(sessao)


@rotas.put("/metas", response_model=list[CategoriaSaida])
def salvar_metas(metas: list[MetaEntrada], sessao: Sessao):
    return categorias.salvar_metas(sessao, [(m.categoria_id, m.meta_percentual) for m in metas])
