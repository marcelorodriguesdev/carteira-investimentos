from fastapi import APIRouter

from app.esquemas.ativos import AtivoEdicao, AtivoNovo, AtivoSaida, RemocaoSaida, ValorNovo, ValorSaida
from app.rotas.comum import Provedor, Sessao
from app.servicos import ativos

rotas = APIRouter(prefix="/ativos", tags=["ativos"])


@rotas.get("", response_model=list[AtivoSaida])
def listar(sessao: Sessao):
    return ativos.listar(sessao)


@rotas.post("", response_model=AtivoSaida, status_code=201)
def criar(dados: AtivoNovo, sessao: Sessao, provedor: Provedor):
    return ativos.criar(sessao, provedor, dados)


@rotas.put("/{ativo_id}", response_model=AtivoSaida)
def editar(ativo_id: int, dados: AtivoEdicao, sessao: Sessao, provedor: Provedor):
    return ativos.editar(sessao, provedor, ativo_id, dados)


@rotas.delete("/{ativo_id}", response_model=RemocaoSaida)
def remover(ativo_id: int, sessao: Sessao):
    return {"resultado": ativos.remover(sessao, ativo_id)}


@rotas.get("/{ativo_id}/valores", response_model=list[ValorSaida])
def listar_valores(ativo_id: int, sessao: Sessao):
    return ativos.listar_valores(sessao, ativo_id)


@rotas.post("/{ativo_id}/valores", response_model=AtivoSaida, status_code=201)
def atualizar_valor(ativo_id: int, dados: ValorNovo, sessao: Sessao):
    return ativos.atualizar_valor(sessao, ativo_id, dados.valor, dados.movimentacao)


@rotas.delete("/{ativo_id}/valores/{valor_id}", response_model=AtivoSaida)
def desfazer_valor(ativo_id: int, valor_id: int, sessao: Sessao):
    return ativos.desfazer_valor(sessao, ativo_id, valor_id)
