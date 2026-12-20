from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import Field

from app.esquemas.comum import DecimalTexto, Dinheiro, Entrada, Preco, Quantidade, Saida, texto
from app.esquemas.tags import TagSaida
from app.modelos.enums import ModoPreco, Moeda, OrigemValor, Subtipo


class AtivoEdicao(Entrada):
    categoria_id: int
    nome: texto(120)
    ticker: texto(24) | None = None
    subtipo: Subtipo
    quantidade: Quantidade = Decimal(0)
    preco_manual: Preco | None = None  # enquanto existir, vale no lugar do Yahoo
    nota: Annotated[DecimalTexto, Field(ge=0, le=10, multiple_of=1)] | None = None
    ativo_em_watchlist: bool = False
    valor_aplicado: Dinheiro | None = None
    vencimento: texto(60) | None = None
    indexador: texto(60) | None = None
    tag_ids: list[int] = []


class AtivoNovo(AtivoEdicao):
    modo_preco: ModoPreco
    valor_atual_manual: Dinheiro | None = None


class AtivoSaida(Saida):
    id: int
    categoria_id: int
    nome: str
    ticker: str | None
    subtipo: Subtipo
    modo_preco: ModoPreco
    quantidade: Decimal
    valor_atual_manual: Decimal | None
    preco_manual: Decimal | None
    moeda: Moeda
    nota: Decimal | None
    ativo_em_watchlist: bool
    valor_aplicado: Decimal | None
    vencimento: str | None
    indexador: str | None
    atualizado_em: datetime
    tags: list[TagSaida]


class RemocaoSaida(Saida):
    resultado: str  # "apagado" ou "arquivado"


class ValorNovo(Entrada):
    valor: Dinheiro
    # True quando a diferença é dinheiro que entrou ou saiu, e não rendimento.
    movimentacao: bool = False


class ValorSaida(Saida):
    id: int
    data: datetime
    valor: Decimal
    origem: OrigemValor
