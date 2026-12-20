"""What each asset is worth, with the saved prices and FX rate."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.currency import CENT, Value, in_both_currencies
from app.market.base import FX_TICKER
from app.models import Asset, Quote
from app.models.enums import PricingMode


@dataclass(frozen=True)
class Price:
    value: Decimal
    source: str  # "yahoo" or "manual"
    updated_at: datetime | None = None


class Pricer:
    def __init__(self, session: Session):
        self.quotes = {c.ticker: c for c in session.scalars(select(Quote))}
        self.fx_quote = self.quotes.get(FX_TICKER)
        self.fx_rate = self.fx_quote.price if self.fx_quote else None

    def price(self, asset: Asset) -> Price | None:
        if asset.pricing_mode == PricingMode.MANUAL:
            return None
        if asset.manual_price is not None:
            return Price(asset.manual_price, "manual")
        quote = self.quotes.get(asset.ticker)
        return Price(quote.price, "yahoo", quote.updated_at) if quote else None

    def session_change(self, asset: Asset) -> Decimal | None:
        """Percent change over the previous close, only with a Yahoo price."""
        price = self.price(asset)
        if price is None or price.source != "yahoo":
            return None
        previous = self.quotes[asset.ticker].previous_close
        return ((price.value / previous - 1) * 100).quantize(CENT) if previous else None

    def native_amount(self, asset: Asset) -> Decimal | None:
        """None when there is a position but no known price."""
        if asset.pricing_mode == PricingMode.MANUAL:
            return asset.manual_value
        if not asset.quantity:
            return Decimal(0)
        price = self.price(asset)
        return asset.quantity * price.value if price else None

    def value(self, asset: Asset) -> Value | None:
        native = self.native_amount(asset)
        return None if native is None else in_both_currencies(native, asset.currency, self.fx_rate)
