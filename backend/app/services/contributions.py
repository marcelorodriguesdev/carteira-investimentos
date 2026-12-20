"""Reviews, confirms and undoes contributions."""

import hashlib
import json
from decimal import Decimal
from threading import Lock

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.domain.allocation import Purchase, calculate_purchase
from app.domain.currency import cents
from app.errors import DomainError, not_found
from app.schemas.contributions import NewContribution, NewItem, ReviewIn
from app.models import Contribution, ContributionItem, Asset, CashFlow, ManualValue
from app.models.enums import PricingMode, Currency, ValueSource, ContributionStatus, CashFlowType
from app.services import settings, cash_flows
from app.services.assets import finish
from app.services.pricing import Pricer
from app.services.simulation import require_fx_rate, uses_whole_shares
from app.types import now

_one_at_a_time = Lock()


def _load(session: Session, ids: list[int]) -> dict[int, Asset]:
    """Reloads from the database and, on Postgres, locks the rows until the transaction ends."""
    if len(ids) != len(set(ids)):
        raise DomainError("O mesmo ativo aparece duas vezes")
    found = {
        a.id: a
        for a in session.scalars(
            select(Asset)
            .where(Asset.id.in_(ids), Asset.archived_at.is_(None))
            .order_by(Asset.id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
    }
    if len(found) != len(ids):
        raise not_found("Ativo")
    return found


def _buy(asset: Asset, value: Decimal, price: Decimal | None, fx_rate: Decimal, whole: bool) -> Purchase:
    if (asset.pricing_mode == PricingMode.MARKET) != (price is not None):
        raise DomainError(f"{asset.name} mudou ou está sem preço. Simule de novo", 409)
    return calculate_purchase(value, price, fx_rate if asset.currency == Currency.USD else None, whole)


def review(session: Session, data: ReviewIn) -> dict:
    """Works out what each amount actually buys. Nothing is saved."""
    assets = _load(session, [i.asset_id for i in data.items])
    pricer = Pricer(session)
    fx_rate = data.fx_rate or require_fx_rate(pricer)
    parameters = settings.get(session)
    items, warnings = [], []
    for item in data.items:
        asset = assets[item.asset_id]
        price = pricer.price(asset)
        purchase = _buy(
            asset, item.amount_brl, price and price.value, fx_rate, uses_whole_shares(asset, parameters)
        )
        if purchase.quantity == 0:
            warnings.append(f"O valor de {asset.name} não alcança uma cota e ficou de fora.")
            continue
        items.append(
            {
                "asset_id": asset.id,
                "name": asset.name,
                "ticker": asset.ticker,
                "currency": asset.currency,
                "entered_amount": cents(item.amount_brl),
                "price": price and price.value,
                "amount_brl": cents(purchase.amount_brl),
                "native_amount": purchase.native_amount,
                "quantity": purchase.quantity,
            }
        )
    return {
        "fx_rate": fx_rate,
        "total_brl": sum((i["amount_brl"] for i in items), Decimal("0.00")),
        "items": items,
        "warnings": warnings,
    }


def _digest(data: NewContribution) -> str:
    """Identifies the content, so a repeated key cannot hide a different contribution."""
    content = {
        "fx_rate": f"{data.fx_rate.normalize():f}",
        "items": sorted(
            [i.asset_id, f"{i.amount_brl.normalize():f}", None if i.price is None else f"{i.price.normalize():f}"]
            for i in data.items
        ),
    }
    return hashlib.sha256(json.dumps(content).encode()).hexdigest()


def confirm(session: Session, data: NewContribution) -> Contribution:
    """Saves everything in one transaction. Repeating the request returns the saved contribution."""
    digest = _digest(data)
    with _one_at_a_time:
        existing = session.scalar(select(Contribution).where(Contribution.idempotency_key == data.key))
        if existing:
            if existing.content_hash != digest:
                raise DomainError("Este aporte já foi registrado com outros valores. Simule de novo", 409)
            return existing

        # The insert comes first: on SQLite it locks the database, so whatever is read next is current.
        contribution = Contribution(
            idempotency_key=data.key, content_hash=digest, data=now(),
            total_brl=Decimal(0), fx_rate_used=data.fx_rate,
        )
        session.add(contribution)
        session.flush()
        assets = _load(session, [i.asset_id for i in data.items])
        # Old positions still without a cash flow must go in first, or they would become gain.
        cash_flows.record_pending(session)
        market_fx_rate = require_fx_rate(Pricer(session))
        parameters = settings.get(session)
        for item in data.items:
            asset = assets[item.asset_id]
            purchase = _buy(asset, item.amount_brl, item.price, data.fx_rate, uses_whole_shares(asset, parameters))
            if purchase.quantity == 0:
                raise DomainError(f"O valor de {asset.name} não alcança uma cota. Revise de novo", 409)
            _apply(session, contribution, asset, item, purchase, market_fx_rate)
        contribution.total_brl = sum(i.amount_brl for i in contribution.items)
        finish(session)
        return contribution


def _apply(
    session: Session, contribution: Contribution, asset: Asset, item: NewItem, purchase: Purchase, market_fx_rate: Decimal
) -> None:
    contribution.items.append(
        ContributionItem(
            asset=asset, amount_brl=purchase.amount_brl, native_amount=purchase.native_amount, price_used=item.price,
            quantity=purchase.quantity, score=item.score, reason=item.reason,
        )
    )
    if asset.pricing_mode == PricingMode.MARKET:
        asset.quantity += purchase.quantity
    else:
        asset.manual_value += purchase.native_amount
        # The date equal to the contribution's is what links both when undoing.
        session.add(
            ManualValue(
                asset_id=asset.id, data=contribution.data, value=asset.manual_value, source=ValueSource.CONTRIBUTION
            )
        )
    asset.on_watchlist = False
    asset.updated_at = now()
    # Records what was paid, not position × price: spread and rounding are a cost.
    usd = purchase.native_amount if asset.currency == Currency.USD else cents(purchase.amount_brl / market_fx_rate)
    session.add(
        CashFlow(
            asset_id=asset.id, contribution_id=contribution.id, kind=CashFlowType.CONTRIBUTION,
            amount_brl=purchase.amount_brl, amount_usd=usd,
        )
    )


def _last_confirmed(session: Session) -> int | None:
    return session.scalar(
        select(Contribution.id).where(Contribution.status == ContributionStatus.CONFIRMED).order_by(Contribution.id.desc()).limit(1)
    )


def list_all(session: Session) -> list[dict]:
    last = _last_confirmed(session)
    lookup = (
        select(Contribution)
        .order_by(Contribution.id.desc())
        .options(selectinload(Contribution.items).selectinload(ContributionItem.asset))
    )
    return [describe(a, a.id == last) for a in session.scalars(lookup)]


def describe(contribution: Contribution, can_undo: bool) -> dict:
    return {
        "id": contribution.id,
        "data": contribution.data,
        "total_brl": contribution.total_brl,
        "fx_rate_used": contribution.fx_rate_used,
        "status": contribution.status,
        "can_undo": can_undo,
        "items": [
            {
                "asset_id": i.asset_id, "name": i.asset.name, "ticker": i.asset.ticker, "currency": i.asset.currency,
                "amount_brl": i.amount_brl, "native_amount": i.native_amount, "price": i.price_used,
                "quantity": i.quantity, "reason": i.reason,
            }
            for i in contribution.items
        ],
    }


def undo(session: Session, contribution_id: int) -> Contribution:
    """Only the last one. Takes the id so a double click cannot undo two."""
    with _one_at_a_time:
        contribution = session.get(Contribution, contribution_id, with_for_update=True)
        if contribution is None:
            raise not_found("Aporte")
        if contribution.status == ContributionStatus.UNDONE:
            return contribution
        if contribution_id != _last_confirmed(session):
            raise DomainError("Só o último aporte pode ser desfeito", 409)
        contribution.status = ContributionStatus.UNDONE
        session.flush()
        for item in contribution.items:
            _revert(session, contribution, item)
        # The offsetting flow uses the original amounts: the effect on gain goes back to zero.
        for cash_flow in list(session.scalars(select(CashFlow).where(CashFlow.contribution_id == contribution_id))):
            session.add(
                CashFlow(
                    asset_id=cash_flow.asset_id, contribution_id=contribution_id, kind=CashFlowType.ADJUSTMENT,
                    amount_brl=-cash_flow.amount_brl, amount_usd=-cash_flow.amount_usd,
                )
            )
        finish(session)
        return contribution


def _revert(session: Session, contribution: Contribution, item: ContributionItem) -> None:
    asset = item.asset
    session.refresh(asset, with_for_update=True)
    if asset.archived_at is not None:
        raise DomainError(f"{asset.name} foi removido depois do aporte, então ele não pode ser desfeito", 409)
    if asset.pricing_mode == PricingMode.MARKET:
        if asset.quantity < item.quantity:
            raise DomainError(
                f"A quantidade de {asset.name} diminuiu depois do aporte, então ele não pode ser desfeito", 409
            )
        asset.quantity -= item.quantity
        remaining = asset.quantity
    else:
        values = list(
            session.scalars(
                select(ManualValue)
                .where(ManualValue.asset_id == asset.id)
                .order_by(ManualValue.data.desc(), ManualValue.id.desc())
                .limit(2)
            )
        )
        if len(values) < 2 or values[0].data != contribution.data:
            raise DomainError(
                f"O valor de {asset.name} foi atualizado depois do aporte. "
                "Desfaça essa atualização antes, na Carteira",
                409,
            )
        session.delete(values[0])
        asset.manual_value = remaining = values[1].value
    asset.updated_at = now()
    if not remaining:
        asset.on_watchlist = True
