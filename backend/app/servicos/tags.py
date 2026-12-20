from collections import Counter

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.erros import ErroDominio, nao_encontrado
from app.esquemas.tags import CorTag
from app.modelos import Ativo, Tag, ativo_tags


def listar_com_uso(sessao: Session) -> list[dict]:
    uso = dict(
        sessao.execute(
            select(ativo_tags.c.tag_id, func.count())
            .join(Ativo, Ativo.id == ativo_tags.c.ativo_id)
            .where(Ativo.arquivado_em.is_(None))
            .group_by(ativo_tags.c.tag_id)
        ).all()
    )
    tags = sorted(sessao.scalars(select(Tag)), key=lambda t: t.nome.casefold())
    return [{"id": t.id, "nome": t.nome, "cor": t.cor, "total_ativos": uso.get(t.id, 0)} for t in tags]


def _exigir_nome_livre(sessao: Session, nome: str, ignorar: int | None = None) -> list[Tag]:
    # casefold em Python: o lower() do SQLite não trata acentos.
    tags = list(sessao.scalars(select(Tag)))
    if any(t.nome.casefold() == nome.casefold() and t.id != ignorar for t in tags):
        raise ErroDominio(f"Já existe uma tag chamada {nome}", 409)
    return tags


def criar(sessao: Session, nome: str, cor: CorTag | None) -> Tag:
    tags = _exigir_nome_livre(sessao, nome)
    if cor is None:
        usos = Counter(t.cor for t in tags)
        cor = min(CorTag, key=lambda c: usos[c.value])
    tag = Tag(nome=nome, cor=cor.value)
    sessao.add(tag)
    sessao.commit()
    return tag


def editar(sessao: Session, tag_id: int, nome: str, cor: CorTag) -> Tag:
    tag = sessao.get(Tag, tag_id)
    if tag is None:
        raise nao_encontrado("Tag")
    _exigir_nome_livre(sessao, nome, ignorar=tag_id)
    tag.nome, tag.cor = nome, cor.value
    sessao.commit()
    return tag


def remover(sessao: Session, tag_id: int) -> None:
    tag = sessao.get(Tag, tag_id)
    if tag is None:
        raise nao_encontrado("Tag")
    sessao.delete(tag)
    sessao.commit()
