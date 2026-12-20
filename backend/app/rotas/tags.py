from fastapi import APIRouter

from app.esquemas.tags import TagComUso, TagEdicao, TagNova, TagSaida
from app.rotas.comum import Sessao
from app.servicos import tags

rotas = APIRouter(prefix="/tags", tags=["tags"])


@rotas.get("", response_model=list[TagComUso])
def listar(sessao: Sessao):
    return tags.listar_com_uso(sessao)


@rotas.post("", response_model=TagSaida, status_code=201)
def criar(dados: TagNova, sessao: Sessao):
    return tags.criar(sessao, dados.nome, dados.cor)


@rotas.put("/{tag_id}", response_model=TagSaida)
def editar(tag_id: int, dados: TagEdicao, sessao: Sessao):
    return tags.editar(sessao, tag_id, dados.nome, dados.cor)


@rotas.delete("/{tag_id}", status_code=204)
def remover(tag_id: int, sessao: Sessao):
    tags.remover(sessao, tag_id)
