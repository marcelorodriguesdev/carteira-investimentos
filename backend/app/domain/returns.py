"""Separates what the portfolio earned from the money that came in. Pure functions."""

from dataclasses import dataclass
from decimal import Decimal

from app.domain.currency import Value
from app.domain.currency import percent as proportion


@dataclass(frozen=True)
class Change:
    gain: Value  # how much the investments earned
    percent_brl: Decimal | None
    percent_usd: Decimal | None
    growth: Value  # total difference, including the money that came in


def _minus(a: Decimal | None, b: Decimal | None) -> Decimal | None:
    return None if a is None or b is None else a - b


def _percent(gain: Decimal | None, base: Decimal | None, inflows: Decimal | None) -> Decimal | None:
    """Over the money that was invested: the starting value plus what came in later."""
    if gain is None or base is None or inflows is None:
        return None
    invested = base + max(inflows, Decimal(0))
    return proportion(Value(gain, None), Value(invested, None)) if invested > 0 else None


def calculate(current: Value, base: Value, inflows: Value) -> Change:
    """`inflows` is the balance of the cash flows (contributions minus withdrawals) since `base`."""
    growth = Value(_minus(current.brl, base.brl), _minus(current.usd, base.usd))
    gain = Value(_minus(growth.brl, inflows.brl), _minus(growth.usd, inflows.usd))
    return Change(
        gain=gain,
        percent_brl=_percent(gain.brl, base.brl, inflows.brl),
        percent_usd=_percent(gain.usd, base.usd, inflows.usd),
        growth=growth,
    )
