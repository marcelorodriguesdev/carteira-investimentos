"""How to split the contribution money. Pure functions that always add up to the cent."""

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import ROUND_DOWN, Decimal
from fractions import Fraction

ZERO = Decimal("0.00")


def _close_cents(total: int, ideal: Sequence[Fraction]) -> list[Decimal]:
    """Rounds down and gives the remaining cents to whoever lost the most."""
    floors = [int(i) for i in ideal]
    by_loss = sorted(range(len(ideal)), key=lambda i: ideal[i] - floors[i], reverse=True)
    for i in by_loss[: total - sum(floors)]:
        floors[i] += 1
    return [Decimal(p) / 100 for p in floors]


def split(total: Decimal, weights: Sequence[Decimal]) -> list[Decimal]:
    """Splits in proportion to the weights. All-zero weights split evenly."""
    if not weights:
        return []
    fractions = [Fraction(p) for p in weights]
    if not sum(fractions):
        fractions = [Fraction(1)] * len(weights)
    cents = int(total * 100)
    total_sum = sum(fractions)
    return _close_cents(cents, [cents * f / total_sum for f in fractions])


@dataclass(frozen=True)
class CategoryBalance:
    id: int
    target: Decimal  # percent, 0 to 100
    value: Decimal
    eligible: bool = True  # has some asset that can receive money


@dataclass(frozen=True)
class CategoryAllocation:
    id: int
    goal: Decimal
    deficit: Decimal
    value: Decimal


def allocate_categories(balances: Sequence[CategoryBalance], contribution: Decimal) -> list[CategoryAllocation]:
    """Sends the contribution to the categories below target, in proportion to what each one lacks.

    A category without an eligible asset yields its share to the others. With no deficit among the
    eligible ones, the targets' proportion applies. A 0% target never receives.
    """
    future = sum((s.value for s in balances), ZERO) + contribution
    goals = [s.target * future / 100 for s in balances]
    deficits = [max(ZERO, goal - s.value) for s, goal in zip(balances, goals, strict=True)]

    weights = [d if s.eligible else ZERO for s, d in zip(balances, deficits, strict=True)]
    if not sum(weights):
        weights = [s.target if s.eligible else ZERO for s in balances]
    values = split(contribution, weights) if sum(weights) else [ZERO] * len(balances)
    return [
        CategoryAllocation(s.id, goal, deficit, value)
        for s, goal, deficit, value in zip(balances, goals, deficits, values, strict=True)
    ]


def effective_cap(concentration: Decimal, how_many: int) -> Fraction:
    """With few assets the cap cannot add up to 100%. It then relaxes, but still lets the score
    matter: with two assets, up to 75% in one of them."""
    cap = Fraction(concentration) / 100
    return cap if cap * how_many >= 1 else min(Fraction(1), Fraction(3, 2 * how_many))


def distribute(total: Decimal, scores: Sequence[Decimal], concentration: Decimal) -> list[Decimal]:
    """Splits in proportion to the scores, never above the per-asset cap."""
    if not scores:
        return []
    cents = int(total * 100)
    cap = effective_cap(concentration, len(scores)) * cents
    ideal = [Fraction(0)] * len(scores)
    free = set(range(len(scores)))
    remaining = Fraction(cents)
    while free:
        total_sum = sum(Fraction(scores[i]) for i in free)
        part = {i: remaining * (Fraction(scores[i]) / total_sum if total_sum else Fraction(1, len(free))) for i in free}
        above = {i for i in free if part[i] > cap}
        if not above:
            for i in free:
                ideal[i] = part[i]
            break
        for i in above:
            ideal[i] = cap
            remaining -= cap
        free -= above
    return _close_cents(cents, ideal)


def distribute_with_minimum(
    total: Decimal, scores: Sequence[Decimal], concentration: Decimal, minimum: Decimal
) -> list[Decimal]:
    """Like `distribute`, but drops the lowest scores to avoid scattering crumbs."""
    chosen = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
    while True:
        values = distribute(total, [scores[i] for i in chosen], concentration)
        if len(chosen) <= 1 or min(values) >= minimum:
            break
        chosen.pop()
    result = [ZERO] * len(scores)
    for i, value in zip(chosen, values, strict=True):
        result[i] = value
    return result


def buy_shares(
    values: Sequence[Decimal], prices: Sequence[Decimal], concentration: Decimal
) -> tuple[list[int], Decimal]:
    """Turns amounts into whole shares and spends the leftover on more shares, starting with whoever
    ended up furthest from the suggested amount. Returns the shares and what did not fit."""
    total = sum(values, ZERO)
    shares = [int(v // p) for v, p in zip(values, prices, strict=True)]
    leftover = total - sum((c * p for c, p in zip(shares, prices, strict=True)), ZERO)
    cap = effective_cap(concentration, len(values)) * Fraction(total) if values else Fraction(0)

    def fits(i: int) -> bool:
        if not values[i] or prices[i] > leftover:
            return False
        return shares[i] == 0 or Fraction((shares[i] + 1) * prices[i]) <= cap

    while candidates := [i for i in range(len(values)) if fits(i)]:
        chosen = max(candidates, key=lambda i: values[i] - shares[i] * prices[i])
        shares[chosen] += 1
        leftover -= prices[chosen]
    return shares, leftover


@dataclass(frozen=True)
class Purchase:
    amount_brl: Decimal
    native_amount: Decimal
    quantity: Decimal | None  # None for manually valued assets


def calculate_purchase(
    amount_brl: Decimal, price: Decimal | None, fx_rate: Decimal | None, whole_shares: bool
) -> Purchase:
    """What an amount in reais buys. `fx_rate` is only given for dollar assets."""
    native = amount_brl / fx_rate if fx_rate else amount_brl
    if price is None:
        return Purchase(amount_brl, native.quantize(Decimal("0.01")), None)
    if whole_shares:
        shares = native // price
        spent = (shares * price).quantize(Decimal("0.01"))
        return Purchase((spent * fx_rate).quantize(Decimal("0.01")) if fx_rate else spent, spent, shares)
    quantity = (native / price).quantize(Decimal("0.00000001"), rounding=ROUND_DOWN)
    return Purchase(amount_brl, native.quantize(Decimal("0.01")), quantity)
