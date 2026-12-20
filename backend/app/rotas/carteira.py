from fastapi import APIRouter

from app.erros import nao_encontrado
from app.esquemas.carteira import AtualizacaoSaida, CarteiraSaida, TickerSaida
from app.modelos import Categoria
from app.rotas.comum import Provedor, Sessao
from app.servicos import carteira, cotacoes
from app.servicos.ativos import normalizar_ticker

rotas = APIRouter(tags=["carteira"])


@rotas.get("/carteira", response_model=CarteiraSaida)
def ver(sessao: Sessao):
    return carteira.montar(sessao)


@rotas.post("/cotacoes/atualizar", response_model=AtualizacaoSaida)
def atualizar(sessao: Sessao, provedor: Provedor, forcar: bool = False):
    return cotacoes.atualizar(sessao, provedor, forcar)


@rotas.get("/mercado/ticker", response_model=TickerSaida)
def consultar_ticker(ticker: str, categoria_id: int, sessao: Sessao, provedor: Provedor):
    categoria = sessao.get(Categoria, categoria_id)
    if categoria is None:
        raise nao_encontrado("Categoria")
    dados = cotacoes.consultar(
        sessao, provedor, normalizar_ticker(ticker, categoria.slug), categoria.moeda_base
    )
    sessao.commit()
    return dados
