"""Conversion between reais and dollars. Pure functions, no database or network."""

from collections.abc import Iterable
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from app.models.enums import Currency

CENT = Decimal("0.01")


def cents(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class Value:
    """The same value in both currencies. None when there is no FX rate to convert."""

    brl: Decimal | None
    usd: Decimal | None


ZERO = Value(Decimal("0.00"), Decimal("0.00"))


def in_both_currencies(value: Decimal, currency: Currency, fx_rate: Decimal | None) -> Value:
    """`fx_rate` is the price of one dollar in reais."""
    native = cents(value)
    if not value:
        return ZERO
    if currency == Currency.BRL:
        return Value(native, cents(value / fx_rate) if fx_rate else None)
    return Value(cents(value * fx_rate) if fx_rate else None, native)


def add_up(values: Iterable[Value]) -> Value:
    """An unconverted part invalidates the total in that currency instead of shrinking it."""
    values = list(values)

    def total(parts: list[Decimal | None]) -> Decimal | None:
        return None if None in parts else sum(parts, Decimal("0.00"))

    return Value(total([v.brl for v in values]), total([v.usd for v in values]))


def percent(part: Value, whole: Value) -> Decimal | None:
    """Uses the currency available on both sides."""
    for a, b in ((part.brl, whole.brl), (part.usd, whole.usd)):
        if a is not None and b:
            return (a * 100 / b).quantize(CENT, rounding=ROUND_HALF_UP)
    return None
