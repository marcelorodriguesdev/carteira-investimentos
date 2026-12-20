"""Joins the saved portfolio with the contribution engine. Only reads the database."""

from decimal import Decimal

from sqlalchemy.orm import Session

from app.domain.allocation import (
    CategoryBalance,
    allocate_categories,
    calculate_purchase,
    buy_shares,
    distribute_with_minimum,
)
from app.domain.currency import CENT, cents
from app.domain.parameters import Parameters
from app.domain.score import Candidate, goals_by_rating, number_text, score_candidate
from app.errors import DomainError
from app.models import Asset
from app.models.enums import PricingMode, Currency
from app.services import assets, portfolio, categories, settings, fundamentals
from app.services.pricing import Pricer

ZERO = Decimal("0.00")


def uses_whole_shares(asset: Asset, parameters: Parameters) -> bool:
    return parameters.whole_shares_b3 and (asset.ticker or "").endswith(".SA")


def require_fx_rate(pricer: Pricer) -> Decimal:
    if not pricer.fx_rate:
        raise DomainError("Ainda não há cotação do dólar. Atualize as cotações e tente de novo", 503)
    return pricer.fx_rate


def _names(asset_list: list[Asset]) -> str:
    names = [a.name for a in asset_list]
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} e {names[-1]}"


def simulate(session: Session, contribution: Decimal) -> dict:
    contribution = cents(contribution)
    pricer = Pricer(session)
    fx_rate = require_fx_rate(pricer)
    parameters = settings.get(session)
    companies = fundamentals.list_all(session)
    warnings = []

    asset_list = assets.list_all(session)
    prices = {a.id: pricer.price(a) for a in asset_list}
    values = {a.id: pricer.value(a) for a in asset_list}
    missing_price = [a for a in asset_list if a.pricing_mode == PricingMode.MARKET and prices[a.id] is None]
    if missing_price:
        warnings.append(f"Sem preço e fora das contas: {_names(missing_price)}.")
    available = [a for a in asset_list if a not in missing_price]
    suggestible = [a for a in available if a.rating != 0]

    all_categories = categories.list_all(session)
    balances = [
        CategoryBalance(
            c.id,
            c.target_percent,
            sum((values[a.id].brl for a in available if a.category_id == c.id), ZERO),
            any(a.category_id == c.id for a in suggestible),
        )
        for c in all_categories
    ]
    total = sum((s.value for s in balances), ZERO)
    allocations = allocate_categories(balances, contribution)

    items, digest = [], []
    for category, balance, allocation in zip(all_categories, balances, allocations, strict=True):
        if allocation.deficit and not balance.eligible:
            warnings.append(
                f"{category.name} está abaixo da meta, mas não tem ativo que possa receber. "
                "A parte dela foi para as outras categorias."
            )
        in_category = [a for a in available if a.category_id == category.id]
        custom = any(a.category_target is not None for a in in_category)
        if custom:
            # The owner set each asset's share: money follows the gaps, like between categories.
            group = [a for a in suggestible if a.category_id == category.id and (a.category_target or 0) > 0]
            unset = [a for a in in_category if a.category_target is None]
            if unset:
                warnings.append(f"Sem meta dentro de {category.name}, não recebe aporte: {_names(unset)}.")
            by_asset = {
                a.id: s
                for a, s in zip(
                    in_category,
                    allocate_categories(
                        [
                            CategoryBalance(a.id, a.category_target or ZERO, values[a.id].brl, a in group)
                            for a in in_category
                        ],
                        allocation.value,
                    ),
                    strict=True,
                )
            }
            goals = [by_asset[a.id].goal for a in group]
        else:
            group = [a for a in suggestible if a.category_id == category.id]
            goals = goals_by_rating(allocation.goal, [a.rating for a in group])
        scores = [
            score_candidate(
                Candidate(
                    kind=a.subtype.value,
                    price=prices[a.id] and prices[a.id].value,
                    rating=a.rating,
                    current_value=values[a.id].brl,
                    goal_value=goal,
                    fundamentals=companies.get(a.ticker),
                ),
                parameters,
            )
            for a, goal in zip(group, goals, strict=True)
        ]
        if custom:
            suggested = [by_asset[a.id].value for a in group]
        else:
            suggested = distribute_with_minimum(
                allocation.value, [s.points for s in scores], parameters.max_concentration, parameters.min_per_asset
            )
        if group and all(uses_whole_shares(a, parameters) for a in group):
            quotes = [prices[a.id].value for a in group]
            shares, _ = buy_shares(suggested, quotes, Decimal(1) if custom else parameters.max_concentration)
            # Rounds up: the amount must buy the same number of shares again.
            suggested = [(n * p).quantize(CENT, rounding="ROUND_CEILING") for n, p in zip(shares, quotes, strict=True)]

        current = balance.value * 100 / total if total else ZERO
        distance = category.target_percent - current
        context = f"{category.name} {number_text(distance)} p.p. abaixo da meta" if distance >= Decimal("0.1") else None
        for asset, score, suggested_value in zip(group, scores, suggested, strict=True):
            items.append(_item(asset, pricer, parameters, fx_rate, suggested_value, score, context))
        digest.append(
            {
                "category_id": category.id,
                "target": category.target_percent,
                "current_percent": cents(current),
                "percent_after": cents((balance.value + sum(suggested, ZERO)) * 100 / (total + contribution)),
                "value": cents(sum(suggested, ZERO)),
            }
        )

    for asset in available:
        if asset.rating == 0:
            items.append(_item(asset, pricer, parameters, fx_rate, ZERO, None, None))
    allocated = sum((i["amount_brl"] for i in items), ZERO)
    if not suggestible:
        warnings.append("Nenhum ativo pode receber aporte. Cadastre um ativo ou revise as notas 0.")
    elif not allocated and contribution:
        warnings.append("O valor não alcança uma cota dos ativos sugeridos.")
    return {
        "amount_brl": contribution,
        "fx_rate": portfolio.summarize_fx_rate(pricer),
        "unallocated": contribution - allocated,
        "categories": digest,
        "items": sorted(items, key=lambda i: (-i["amount_brl"], -(i["score"] or 0), i["name"].casefold())),
        "warnings": warnings,
    }


def _item(asset, pricer, parameters, fx_rate, value, score, context) -> dict:
    price = pricer.price(asset)
    whole = uses_whole_shares(asset, parameters)
    purchase = calculate_purchase(
        value, price and price.value, fx_rate if asset.currency == Currency.USD else None, whole
    )
    parts = [context, *score.highlights] if score else ["Nota 0, fora das sugestões"]
    text = "; ".join(p for p in parts if p)
    return {
        "asset_id": asset.id,
        "name": asset.name,
        "ticker": asset.ticker,
        "category_id": asset.category_id,
        "currency": asset.currency,
        "price": price and price.value,
        "whole_shares": whole,
        "amount_brl": cents(value),
        "native_amount": purchase.native_amount,
        "quantity": purchase.quantity,
        "reason": text[:1].upper() + text[1:],
        "score": score and score.points,
        "components": score.components if score else [],
        "no_fundamentals": bool(score and score.no_fundamentals),
        "incomplete_data": bool(score and score.incomplete_data),
    }
