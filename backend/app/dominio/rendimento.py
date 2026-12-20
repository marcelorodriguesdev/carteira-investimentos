"""Separa o que a carteira rendeu do que entrou de dinheiro. Funções puras."""

from dataclasses import dataclass
from decimal import Decimal

from app.dominio.moeda import Valor
from app.dominio.moeda import percentual as proporcao


@dataclass(frozen=True)
class Variacao:
    rendimento: Valor  # quanto os investimentos renderam
    percentual_brl: Decimal | None
    percentual_usd: Decimal | None
    crescimento: Valor  # diferença total, com o dinheiro que entrou


def _menos(a: Decimal | None, b: Decimal | None) -> Decimal | None:
    return None if a is None or b is None else a - b


def _percentual(rendimento: Decimal | None, base: Decimal | None, entradas: Decimal | None) -> Decimal | None:
    """Sobre o dinheiro que estava aplicado: o valor inicial mais o que entrou depois."""
    if rendimento is None or base is None or entradas is None:
        return None
    aplicado = base + max(entradas, Decimal(0))
    return proporcao(Valor(rendimento, None), Valor(aplicado, None)) if aplicado > 0 else None


def calcular(atual: Valor, base: Valor, entradas: Valor) -> Variacao:
    """`entradas` é o saldo dos fluxos (aportes menos resgates) desde a `base`."""
    crescimento = Valor(_menos(atual.brl, base.brl), _menos(atual.usd, base.usd))
    rendimento = Valor(_menos(crescimento.brl, entradas.brl), _menos(crescimento.usd, entradas.usd))
    return Variacao(
        rendimento=rendimento,
        percentual_brl=_percentual(rendimento.brl, base.brl, entradas.brl),
        percentual_usd=_percentual(rendimento.usd, base.usd, entradas.usd),
        crescimento=crescimento,
    )
