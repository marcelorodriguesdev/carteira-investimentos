from decimal import Decimal

from sqlalchemy import exists, func, select
from sqlalchemy.orm import Session, selectinload

from app.errors import DomainError, not_found
from app.schemas.assets import AssetUpdate, NewAsset
from app.market.base import MarketDataProvider
from app.models import Contribution, ContributionItem, Asset, Category, CashFlow, Tag, ManualValue
from app.models.enums import PricingMode, ValueSource, ContributionStatus, Subtype, CashFlowType
from app.services import quotes, cash_flows, snapshots
from app.services.pricing import Pricer
from app.types import now

SUBTYPES = {
    "stocks": {Subtype.STOCK, Subtype.ETF},
    "br-fixed-income": {Subtype.FIXED_INCOME},
    "crypto": {Subtype.CRYPTO},
    "br-stocks": {Subtype.STOCK, Subtype.FII, Subtype.ETF},
}


def normalize_ticker(ticker: str, slug: str) -> str:
    """Completes the Yahoo suffix: petr4 becomes PETR4.SA and btc becomes BTC-USD."""
    ticker = ticker.strip().upper()
    if slug == "br-stocks" and not ticker.endswith(".SA"):
        return f"{ticker}.SA"
    if slug == "crypto" and "-" not in ticker:
        return f"{ticker}-USD"
    return ticker


def list_all(session: Session) -> list[Asset]:
    assets = session.scalars(
        select(Asset).where(Asset.archived_at.is_(None)).options(selectinload(Asset.tags))
    )
    return sorted(assets, key=lambda a: a.name.casefold())


def get(session: Session, asset_id: int) -> Asset:
    asset = session.get(Asset, asset_id)
    if asset is None or asset.archived_at is not None:
        raise not_found("Ativo")
    return asset


def _apply(session: Session, asset: Asset, data: AssetUpdate) -> None:
    """Validates and copies the fields shared by create and update."""
    category = session.get(Category, data.category_id)
    if category is None:
        raise not_found("Categoria")
    if data.subtype not in SUBTYPES[category.slug]:
        raise DomainError(f"Esse tipo de ativo não pertence a {category.name}")
    if asset.currency and asset.currency != category.base_currency:
        raise DomainError("Não é possível mover o ativo para uma categoria de outra moeda")

    if asset.pricing_mode == PricingMode.MARKET:
        if category.slug == "br-fixed-income":
            raise DomainError("Renda fixa usa valor manual")
        if not data.ticker:
            raise DomainError("Informe o ticker")
        ticker = normalize_ticker(data.ticker, category.slug)
        existing = session.scalar(
            select(Asset.name).where(
                Asset.ticker == ticker, Asset.archived_at.is_(None), Asset.id != (asset.id or 0)
            )
        )
        if existing:
            raise DomainError(f"{ticker} já está na carteira como {existing}", 409)
        position = data.quantity
    else:
        if data.ticker or data.quantity or data.manual_price:
            raise DomainError("Ativo de valor manual não usa ticker, quantidade nem preço")
        ticker = None
        position = asset.manual_value
    if data.on_watchlist and position:
        raise DomainError("Só um ativo sem posição pode ficar na lista de observação")

    tag_ids = set(data.tag_ids)
    tags = list(session.scalars(select(Tag).where(Tag.id.in_(tag_ids))))
    if len(tags) != len(tag_ids):
        raise not_found("Tag")

    if asset.category_id is not None and asset.category_id != category.id:
        asset.category_target = None  # a share of the old category means nothing in the new one
    asset.category = category
    asset.currency = category.base_currency
    asset.ticker = ticker
    asset.tags = tags
    for field in (
        "name", "subtype", "quantity", "manual_price", "rating", "on_watchlist",
        "invested_amount", "applied_at", "maturity", "rate_index",
    ):
        setattr(asset, field, getattr(data, field))


def finish(session: Session) -> None:
    """Ends every position change: completes the cash flows and redoes today's snapshot."""
    session.flush()
    cash_flows.record_pending(session)
    snapshots.record(session)
    session.commit()


def create(session: Session, provider: MarketDataProvider, data: NewAsset) -> Asset:
    manual = data.pricing_mode == PricingMode.MANUAL
    if manual != (data.manual_value is not None):
        raise DomainError("Informe o valor atual" if manual else "Ativo de mercado não usa valor manual")
    asset = Asset(pricing_mode=data.pricing_mode, manual_value=data.manual_value)
    with session.no_autoflush:
        _apply(session, asset, data)
        if not manual:
            quotes.require_ticker(
                session, provider, asset.ticker, asset.currency,
                has_manual_price=asset.manual_price is not None, accept_no_answer=True,
            )
    if manual:
        asset.manual_values.append(
            ManualValue(value=data.manual_value, source=ValueSource.REGISTRATION)
        )
    session.add(asset)
    session.flush()
    finish(session)
    return asset


def update(session: Session, provider: MarketDataProvider, asset_id: int, data: AssetUpdate) -> Asset:
    asset = get(session, asset_id)
    pricer = Pricer(session)
    ticker_before, quantity_before = asset.ticker, asset.quantity
    value_before = pricer.native_amount(asset)
    had_price = pricer.price(asset) is not None

    with session.no_autoflush:
        _apply(session, asset, data)
        if asset.pricing_mode == PricingMode.MARKET:
            ticker_changed = asset.ticker != ticker_before
            if ticker_changed:
                quotes.require_ticker(
                    session, provider, asset.ticker, asset.currency,
                    has_manual_price=asset.manual_price is not None,
                    # With a position, switching to an unpriced ticker would make the equity disappear.
                    accept_no_answer=not quantity_before,
                )
    session.flush()

    if asset.pricing_mode == PricingMode.MARKET:
        pricer = Pricer(session)
        price = pricer.price(asset)
        if price is None and had_price and asset.quantity:
            raise DomainError("O Yahoo ainda não tem preço para este ativo. Mantenha o preço manual", 409)
        if cash_flows.has_cash_flow(session, asset.id) and price:
            # Only a position change is new money; a price change is gain.
            if ticker_changed:
                entry = asset.quantity * price.value - (value_before or 0)
            else:
                entry = (asset.quantity - quantity_before) * price.value
            cash_flows.record(session, asset, CashFlowType.ADJUSTMENT, entry, pricer.fx_rate)
    finish(session)
    return asset


def remove(session: Session, asset_id: int) -> str:
    """Deletes the asset, or only archives it when some history depends on it."""
    asset = get(session, asset_id)
    has_history = session.scalar(
        select(
            exists().where(ContributionItem.asset_id == asset_id)
            | exists().where(CashFlow.asset_id == asset_id)
            | (
                select(func.count()).where(ManualValue.asset_id == asset_id).scalar_subquery() > 1
            )
        )
    )
    if has_history:
        pricer = Pricer(session)
        cash_flows.record(
            session, asset, CashFlowType.REMOVAL, -(pricer.native_amount(asset) or 0), pricer.fx_rate
        )
        asset.archived_at = now()
    else:
        session.delete(asset)
    finish(session)
    return "archived" if has_history else "deleted"


def _get_manual(session: Session, asset_id: int) -> Asset:
    asset = get(session, asset_id)
    if asset.pricing_mode != PricingMode.MANUAL:
        raise DomainError("Este ativo não usa valor manual")
    return asset


def list_values(session: Session, asset_id: int) -> list[ManualValue]:
    """Newest first. The id breaks ties between records from the same instant."""
    _get_manual(session, asset_id)
    return list(
        session.scalars(
            select(ManualValue)
            .where(ManualValue.asset_id == asset_id)
            .order_by(ManualValue.data.desc(), ManualValue.id.desc())
        )
    )


def update_value(session: Session, asset_id: int, value: Decimal, is_flow: bool) -> Asset:
    asset = _get_manual(session, asset_id)
    if not is_flow:
        source = ValueSource.GAIN
    elif value == asset.manual_value:
        raise DomainError("O valor não mudou, então não houve aporte nem resgate")
    else:
        source = ValueSource.CONTRIBUTION if value > asset.manual_value else ValueSource.WITHDRAWAL
    difference = value - asset.manual_value
    session.add(ManualValue(asset_id=asset_id, value=value, source=source))
    _set_value(asset, value)
    if is_flow and cash_flows.has_cash_flow(session, asset_id):
        cash_flows.record(session, asset, CashFlowType(source.value), difference, Pricer(session).fx_rate)
    finish(session)
    return asset


def undo_value(session: Session, asset_id: int, value_id: int) -> Asset:
    """Removes the latest update. Takes the id so a double click cannot remove two."""
    asset = _get_manual(session, asset_id)
    values = list_values(session, asset_id)
    if values[0].id != value_id:
        raise DomainError("Só a última atualização pode ser desfeita", 409)
    if len(values) == 1:
        raise DomainError("O valor do cadastro não pode ser desfeito", 409)
    undone, previous = values[0], values[1]
    if session.scalar(
        select(
            exists().where(
                ContributionItem.asset_id == asset_id, ContributionItem.contribution_id == Contribution.id,
                Contribution.data == undone.data, Contribution.status == ContributionStatus.CONFIRMED,
            )
        )
    ):
        raise DomainError("Este valor veio de um aporte. Desfaça o aporte no histórico", 409)
    if undone.source in (ValueSource.CONTRIBUTION, ValueSource.WITHDRAWAL) and cash_flows.has_cash_flow(session, asset_id):
        # Offsets instead of deleting the flow: snapshots already saved counted on it.
        cash_flows.record(
            session, asset, CashFlowType.ADJUSTMENT, previous.value - undone.value, Pricer(session).fx_rate
        )
    session.delete(undone)
    _set_value(asset, previous.value)
    finish(session)
    return asset


def _set_value(asset: Asset, value: Decimal) -> None:
    asset.manual_value = value
    asset.updated_at = now()  # records the check even if the value did not change
    if value:
        asset.on_watchlist = False
