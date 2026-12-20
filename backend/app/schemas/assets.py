from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import Field

from app.schemas.common import DecimalText, Money, Input, Price, Quantity, Output, text
from app.schemas.tags import TagOut
from app.models.enums import PricingMode, Currency, ValueSource, Subtype


class AssetUpdate(Input):
    category_id: int
    name: text(120)
    ticker: text(24) | None = None
    subtype: Subtype
    quantity: Quantity = Decimal(0)
    manual_price: Price | None = None  # while set, it replaces the Yahoo price
    rating: Annotated[DecimalText, Field(ge=0, le=10, multiple_of=1)] | None = None
    on_watchlist: bool = False
    invested_amount: Money | None = None
    maturity: text(60) | None = None
    rate_index: text(60) | None = None
    tag_ids: list[int] = []


class NewAsset(AssetUpdate):
    pricing_mode: PricingMode
    manual_value: Money | None = None


class AssetOut(Output):
    id: int
    category_id: int
    name: str
    ticker: str | None
    subtype: Subtype
    pricing_mode: PricingMode
    quantity: Decimal
    manual_value: Decimal | None
    manual_price: Decimal | None
    currency: Currency
    rating: Decimal | None
    category_target: Decimal | None
    on_watchlist: bool
    invested_amount: Decimal | None
    maturity: str | None
    rate_index: str | None
    updated_at: datetime
    tags: list[TagOut]


class RemovalOut(Output):
    result: str  # "deleted" or "archived"


class NewValue(Input):
    value: Money
    # True when the difference is money that came in or went out, not gain.
    is_flow: bool = False


class ValueOut(Output):
    id: int
    data: datetime
    value: Decimal
    source: ValueSource
