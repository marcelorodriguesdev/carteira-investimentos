from fastapi import APIRouter

from app.dominio.parametros import Parametros
from app.esquemas.aportes import (
    AporteNovo,
    AporteSaida,
    ConfiguracaoSaida,
    RevisaoEntrada,
    RevisaoSaida,
    SimulacaoEntrada,
    SimulacaoSaida,
)
from app.rotas.comum import Provedor, Sessao
from app.servicos import aportes, configuracoes, cotacoes, fundamentos, simulacao

rotas = APIRouter(tags=["aportes"])


@rotas.get("/aportes", response_model=list[AporteSaida])
def listar(sessao: Sessao):
    return aportes.listar(sessao)


@rotas.post("/aportes/simular", response_model=SimulacaoSaida)
def simular(dados: SimulacaoEntrada, sessao: Sessao, provedor: Provedor):
    # Se o Yahoo falhar, a simulação segue com o que está salvo.
    cotacoes.atualizar(sessao, provedor, forcar=False)
    fundamentos.atualizar(sessao, provedor)
    return simulacao.simular(sessao, dados.valor_brl)


@rotas.post("/aportes/revisar", response_model=RevisaoSaida)
def revisar(dados: RevisaoEntrada, sessao: Sessao):
    return aportes.revisar(sessao, dados)


@rotas.post("/aportes", response_model=AporteSaida)
def confirmar(dados: AporteNovo, sessao: Sessao):
    return aportes.descrever(aportes.confirmar(sessao, dados), pode_desfazer=True)


@rotas.post("/aportes/{aporte_id}/desfazer", response_model=AporteSaida)
def desfazer(aporte_id: int, sessao: Sessao):
    return aportes.descrever(aportes.desfazer(sessao, aporte_id), pode_desfazer=False)


@rotas.get("/configuracoes/aporte", response_model=ConfiguracaoSaida)
def ver_configuracao(sessao: Sessao):
    return {"atual": configuracoes.obter(sessao), "padrao": Parametros()}


@rotas.put("/configuracoes/aporte", response_model=ConfiguracaoSaida)
def salvar_configuracao(dados: Parametros, sessao: Sessao):
    configuracoes.salvar(sessao, dados)
    return {"atual": dados, "padrao": Parametros()}
