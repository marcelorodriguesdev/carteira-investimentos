from datetime import UTC, datetime

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.erros import nao_encontrado
from app.esquemas.carteira import AtualizacaoSaida, CarteiraSaida, TickerSaida
from app.esquemas.visao_geral import VisaoGeralSaida
from app.modelos import Categoria
from app.rotas.comum import Provedor, Sessao
from app.servicos import backup, carteira, cotacoes, visao_geral
from app.servicos.ativos import normalizar_ticker

rotas = APIRouter(tags=["carteira"])


@rotas.get("/carteira", response_model=CarteiraSaida)
def ver(sessao: Sessao):
    return carteira.montar(sessao)


@rotas.get("/visao-geral", response_model=VisaoGeralSaida)
def ver_visao_geral(sessao: Sessao):
    return visao_geral.montar(sessao)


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


@rotas.get("/backup", include_in_schema=False)
def baixar_backup(sessao: Sessao):
    """Mesmo conteúdo do script, para salvar pelo navegador ou pelo iPhone."""
    nome = f"carteira-{datetime.now(UTC):%Y%m%d-%H%M%S}.json"
    return JSONResponse(
        backup.exportar(sessao.get_bind()),
        headers={"Content-Disposition": f'attachment; filename="{nome}"', "Cache-Control": "no-store"},
    )
