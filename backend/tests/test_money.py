from decimal import Decimal as D

import pytest

from app.domain.currency import ZERO, Value, in_both_currencies, percent, add_up
from app.models.enums import Currency


@pytest.mark.parametrize(
    "value,currency,fx_rate,brl,usd",
    [
        ("100", Currency.USD, "5.6522", "565.22", "100.00"),
        ("100", Currency.BRL, "5.6522", "100.00", "17.69"),
        ("0.005", Currency.USD, "5", "0.03", "0.01"),  # converts before rounding
        ("100", Currency.USD, None, None, "100.00"),
        ("100", Currency.BRL, None, "100.00", None),
        ("0", Currency.USD, None, "0.00", "0.00"),
    ],
)
def test_in_both_currencies(value, currency, fx_rate, brl, usd):
    result = in_both_currencies(D(value), currency, D(fx_rate) if fx_rate else None)
    assert result == Value(brl and D(brl), usd and D(usd))


def test_sum_does_not_hide_unconverted_part():
    assert add_up([Value(D(1), D(2)), Value(None, D(3))]) == Value(None, D(5))
    assert add_up([]) == ZERO


def test_percent():
    assert percent(Value(D(1), None), Value(D(3), None)) == D("33.33")
    assert percent(Value(None, D(1)), Value(None, D(4))) == D("25.00")
    assert percent(ZERO, ZERO) is None
    assert percent(Value(D(1), None), Value(None, D(1))) is None
