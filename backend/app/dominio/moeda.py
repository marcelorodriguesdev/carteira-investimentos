"""Conversão entre reais e dólares. Funções puras, sem banco nem rede."""

from collections.abc import Iterable
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from app.modelos.enums import Moeda

CENTAVO = Decimal("0.01")


def centavos(valor: Decimal) -> Decimal:
    return valor.quantize(CENTAVO, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class Valor:
    """O mesmo valor nas duas moedas. None quando falta câmbio para converter."""

    brl: Decimal | None
    usd: Decimal | None


ZERO = Valor(Decimal("0.00"), Decimal("0.00"))


def nas_duas_moedas(valor: Decimal, moeda: Moeda, cambio: Decimal | None) -> Valor:
    """`cambio` é o preço de um dólar em reais."""
    nativo = centavos(valor)
    if not valor:
        return ZERO
    if moeda == Moeda.BRL:
        return Valor(nativo, centavos(valor / cambio) if cambio else None)
    return Valor(centavos(valor * cambio) if cambio else None, nativo)


def somar(valores: Iterable[Valor]) -> Valor:
    """Uma parcela sem conversão invalida o total naquela moeda, em vez de diminuí-lo."""
    valores = list(valores)

    def total(parcelas: list[Decimal | None]) -> Decimal | None:
        return None if None in parcelas else sum(parcelas, Decimal("0.00"))

    return Valor(total([v.brl for v in valores]), total([v.usd for v in valores]))


def percentual(parte: Valor, todo: Valor) -> Decimal | None:
    """Usa a moeda disponível nos dois lados."""
    for a, b in ((parte.brl, todo.brl), (parte.usd, todo.usd)):
        if a is not None and b:
            return (a * 100 / b).quantize(CENTAVO, rounding=ROUND_HALF_UP)
    return None
