from datetime import date, datetime
from decimal import Decimal

from app.esquemas.carteira import CambioSaida, CategoriaTotal, ValorSaida
from app.esquemas.comum import Saida
from app.esquemas.tags import TagSaida


class VariacaoSaida(Saida):
    desde: date | None
    rendimento: ValorSaida
    percentual: ValorSaida
    crescimento: ValorSaida


class Variacoes(Saida):
    dia: VariacaoSaida
    mes: VariacaoSaida
    inicio: VariacaoSaida


class CategoriaDesvio(CategoriaTotal):
    meta: Decimal
    desvio: Decimal | None  # pontos percentuais acima (+) ou abaixo (−) da meta


class Movimento(Saida):
    ativo_id: int
    nome: str
    ticker: str
    percentual: Decimal


class TotalPorTag(Saida):
    tag: TagSaida | None  # None reúne os ativos sem tag
    total: ValorSaida
    percentual: Decimal | None


class PontoEvolucao(Saida):
    data: date
    brl: Decimal
    usd: Decimal


class VisaoGeralSaida(Saida):
    total: ValorSaida
    cambio: CambioSaida | None
    cotacoes_em: datetime | None
    sem_preco: int
    total_ativos: int
    variacoes: Variacoes
    categorias: list[CategoriaDesvio]
    altas: list[Movimento]
    baixas: list[Movimento]
    tags: list[TotalPorTag]
    evolucao: list[PontoEvolucao]
