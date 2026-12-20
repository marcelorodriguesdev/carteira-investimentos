from datetime import datetime
from decimal import Decimal

from app.esquemas.ativos import AtivoSaida
from app.esquemas.comum import Saida
from app.mercado.base import MotivoFalha


class ValorSaida(Saida):
    brl: Decimal | None
    usd: Decimal | None


class PrecoSaida(Saida):
    valor: Decimal
    origem: str
    atualizado_em: datetime | None
    atrasado: bool


class CambioSaida(Saida):
    valor: Decimal
    atualizado_em: datetime
    atrasado: bool


class LinhaSaida(Saida):
    ativo: AtivoSaida
    preco: PrecoSaida | None
    valor: ValorSaida | None
    percentual_categoria: Decimal | None
    percentual_carteira: Decimal | None


class CategoriaTotal(Saida):
    categoria_id: int
    total: ValorSaida
    percentual: Decimal | None


class CarteiraSaida(Saida):
    total: ValorSaida
    cambio: CambioSaida | None
    cotacoes_em: datetime | None
    sem_preco: int  # ativos com posição que ficaram fora dos totais
    categorias: list[CategoriaTotal]
    linhas: list[LinhaSaida]


class FalhaSaida(Saida):
    ticker: str
    motivo: MotivoFalha


class AtualizacaoSaida(Saida):
    atualizado_em: datetime | None
    falhas: list[FalhaSaida]


class TickerSaida(Saida):
    ticker: str
    nome: str | None
    tipo: str | None
    preco: Decimal
    moeda: str
