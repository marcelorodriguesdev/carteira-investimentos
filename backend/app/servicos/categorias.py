from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.erros import ErroDominio
from app.modelos import Categoria


def listar(sessao: Session) -> list[Categoria]:
    return list(sessao.scalars(select(Categoria).order_by(Categoria.ordem)))


def salvar_metas(sessao: Session, metas: list[tuple[int, Decimal]]) -> list[Categoria]:
    """Grava todas as metas de uma vez: só assim a soma de 100% é garantida."""
    categorias = listar(sessao)
    novas = dict(metas)
    if len(metas) != len(novas) or novas.keys() != {c.id for c in categorias}:
        raise ErroDominio("Informe a meta de cada categoria exatamente uma vez")
    if sum(novas.values()) != 100:
        raise ErroDominio("As metas precisam somar 100%")
    for categoria in categorias:
        categoria.meta_percentual = novas[categoria.id]
    sessao.commit()
    return categorias
