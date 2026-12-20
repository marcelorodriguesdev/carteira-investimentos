"""Quanto vale cada ativo, com os preços e o câmbio salvos."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.dominio.moeda import CENTAVO, Valor, nas_duas_moedas
from app.mercado.base import TICKER_CAMBIO
from app.modelos import Ativo, Cotacao
from app.modelos.enums import ModoPreco


@dataclass(frozen=True)
class Preco:
    valor: Decimal
    origem: str  # "yahoo" ou "manual"
    atualizado_em: datetime | None = None


class Avaliador:
    def __init__(self, sessao: Session):
        self.cotacoes = {c.ticker: c for c in sessao.scalars(select(Cotacao))}
        self.cotacao_cambio = self.cotacoes.get(TICKER_CAMBIO)
        self.cambio = self.cotacao_cambio.preco if self.cotacao_cambio else None

    def preco(self, ativo: Ativo) -> Preco | None:
        if ativo.modo_preco == ModoPreco.MANUAL:
            return None
        if ativo.preco_manual is not None:
            return Preco(ativo.preco_manual, "manual")
        cotacao = self.cotacoes.get(ativo.ticker)
        return Preco(cotacao.preco, "yahoo", cotacao.atualizado_em) if cotacao else None

    def variacao_pregao(self, ativo: Ativo) -> Decimal | None:
        """Variação percentual sobre o fechamento anterior, só com preço do Yahoo."""
        preco = self.preco(ativo)
        if preco is None or preco.origem != "yahoo":
            return None
        anterior = self.cotacoes[ativo.ticker].fechamento_anterior
        return ((preco.valor / anterior - 1) * 100).quantize(CENTAVO) if anterior else None

    def valor_nativo(self, ativo: Ativo) -> Decimal | None:
        """None quando há posição, mas nenhum preço conhecido."""
        if ativo.modo_preco == ModoPreco.MANUAL:
            return ativo.valor_atual_manual
        if not ativo.quantidade:
            return Decimal(0)
        preco = self.preco(ativo)
        return ativo.quantidade * preco.valor if preco else None

    def valor(self, ativo: Ativo) -> Valor | None:
        nativo = self.valor_nativo(ativo)
        return None if nativo is None else nas_duas_moedas(nativo, ativo.moeda, self.cambio)
