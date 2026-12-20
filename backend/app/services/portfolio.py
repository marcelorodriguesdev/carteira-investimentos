from datetime import timedelta
from decimal import Decimal

from sqlalchemy import select

from sqlalchemy.orm import Session

from app.domain.currency import percent, add_up
from app.domain.returns import asset_performance
from app.models import Asset, CashFlow
from app.models.enums import CashFlowType, Currency, PricingMode
from app.services import assets, categories, snapshots
from app.services.pricing import Pricer
from app.types import now

# Above the cache lifetime: only flags staleness when a refresh really failed.
STALE_AFTER = timedelta(minutes=30)


def summarize_fx_rate(pricer: Pricer) -> dict | None:
    fx_rate = pricer.fx_quote
    return fx_rate and {
        "value": fx_rate.price,
        "updated_at": fx_rate.updated_at,
        "stale": fx_rate.updated_at < now() - STALE_AFTER,
    }


def build(session: Session) -> dict:
    """Full portfolio view. Only reads the database: the screen never waits for Yahoo."""
    pricer = Pricer(session)
    asset_list = assets.list_all(session)
    values = {a.id: pricer.value(a) for a in asset_list}
    known = [a for a in asset_list if values[a.id] is not None]
    total = add_up(values[a.id] for a in known)
    limit = now() - STALE_AFTER

    by_category = []
    totals = {}
    for category in categories.list_all(session):
        totals[category.id] = add_up(values[a.id] for a in known if a.category_id == category.id)
        by_category.append(
            {
                "category_id": category.id,
                "total": totals[category.id],
                "percent": percent(totals[category.id], total),
            }
        )

    performances = _performances(session, [a for a in known if a.pricing_mode == PricingMode.MANUAL], values)
    rows = []
    used = []
    for asset in asset_list:
        price = pricer.price(asset)
        value = values[asset.id]
        if price and price.updated_at:
            used.append(price.updated_at)
        rows.append(
            {
                "asset": asset,
                "price": price
                and {
                    "value": price.value,
                    "source": price.source,
                    "updated_at": price.updated_at,
                    "stale": price.updated_at is not None and price.updated_at < limit,
                },
                "value": value,
                "session_change": pricer.session_change(asset),
                "category_percent": value and percent(value, totals[asset.category_id]),
                "portfolio_percent": value and percent(value, total),
                "performance": performances.get(asset.id),
            }
        )

    fx_rate = pricer.fx_quote
    if fx_rate:
        used.append(fx_rate.updated_at)
    return {
        "total": total,
        "fx_rate": summarize_fx_rate(pricer),
        "quotes_at": max(used, default=None),
        "missing_price": len(asset_list) - len(known),
        "categories": by_category,
        "rows": rows,
    }


def _performances(session: Session, asset_list: list[Asset], values: dict) -> dict:
    """Gain of each manually valued asset, in its own currency, from its cash flows."""
    if not asset_list:
        return {}
    flows = session.scalars(
        select(CashFlow).where(CashFlow.asset_id.in_([a.id for a in asset_list])).order_by(CashFlow.data, CashFlow.id)
    ).all()
    today = snapshots.today()
    result = {}
    for asset in asset_list:
        brl = asset.currency == Currency.BRL
        own = [f for f in flows if f.asset_id == asset.id]
        amount = (lambda f: f.amount_brl) if brl else (lambda f: f.amount_usd)
        registration = [amount(f) for f in own if f.kind == CashFlowType.REGISTRATION]
        later = [amount(f) for f in own if f.kind not in (CashFlowType.REGISTRATION, CashFlowType.REMOVAL)]
        first = own[0].data.astimezone(snapshots.TIMEZONE).date() if own else None
        current = values[asset.id].brl if brl else values[asset.id].usd
        if current is None:
            continue
        performance = asset_performance(
            current,
            sum(registration, Decimal(0)) if registration else None,
            later,
            asset.invested_amount,
            asset.applied_at or first,
            today,
        )
        if performance:
            result[asset.id] = performance
    return result
