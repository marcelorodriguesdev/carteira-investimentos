"""Separates what the portfolio earned from the money that came in. Pure functions."""

from dataclasses import dataclass
from datetime import date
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


@dataclass(frozen=True)
class Performance:
    invested: Decimal
    gain: Decimal
    percent: Decimal
    since: date | None
    annual_percent: Decimal | None  # only with a single application, held for 30 days or more


def asset_performance(
    current: Decimal,
    registration: Decimal | None,
    later_flows: list[Decimal],
    invested_amount: Decimal | None,
    since: date | None,
    today: date,
) -> Performance | None:
    """What one asset earned. The amount the owner says was applied replaces what the registration
    counted, because the money usually went in long before it was registered here."""
    base = invested_amount if invested_amount is not None else registration
    if base is None:
        return None
    invested = base + sum(later_flows, Decimal(0))
    if invested <= 0:
        return None
    gain = current - invested
    annual = None
    days = (today - since).days if since else 0
    if not later_flows and days >= 30 and current > 0:
        # Compound rate: (current / invested) ^ (365 / days) - 1, kept in Decimal.
        annual = (((current / invested).ln() * 365 / days).exp() - 1) * 100
    return Performance(
        invested,
        gain,
        (gain * 100 / invested).quantize(Decimal("0.01")),
        since,
        annual and annual.quantize(Decimal("0.01")),
    )
