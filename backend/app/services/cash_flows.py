"""Records money coming in and going out, so gain is not confused with contributions."""

from decimal import Decimal

from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from app.domain.currency import in_both_currencies
from app.models import Asset, CashFlow
from app.models.enums import CashFlowType
from app.services.pricing import Pricer


def has_cash_flow(session: Session, asset_id: int) -> bool:
    return bool(session.scalar(select(exists().where(CashFlow.asset_id == asset_id))))


def record(
    session: Session, asset: Asset, kind: CashFlowType, native_amount: Decimal | None, fx_rate: Decimal | None
) -> None:
    """Without a price or FX rate there is nothing to record: `record_pending` completes it later."""
    if not native_amount or not fx_rate:
        return
    value = in_both_currencies(native_amount, asset.currency, fx_rate)
    session.add(CashFlow(asset_id=asset.id, kind=kind, amount_brl=value.brl, amount_usd=value.usd))


def record_pending(session: Session) -> None:
    """Records the entry of assets that only now have a price and FX rate to be valued."""
    pricer = Pricer(session)
    without_cash_flow = select(Asset).where(
        Asset.archived_at.is_(None), ~exists().where(CashFlow.asset_id == Asset.id)
    )
    for asset in session.scalars(without_cash_flow):
        record(session, asset, CashFlowType.REGISTRATION, pricer.native_amount(asset), pricer.fx_rate)
