from datetime import date, datetime
from decimal import Decimal

from app.schemas.assets import AssetOut
from app.schemas.common import Output
from app.market.base import FailureReason


class ValueOut(Output):
    brl: Decimal | None
    usd: Decimal | None


class PriceOut(Output):
    value: Decimal
    source: str
    updated_at: datetime | None
    stale: bool


class FxRateOut(Output):
    value: Decimal
    updated_at: datetime
    stale: bool


class PerformanceOut(Output):
    invested: Decimal
    gain: Decimal
    percent: Decimal
    since: date | None
    annual_percent: Decimal | None


class RowOut(Output):
    asset: AssetOut
    price: PriceOut | None
    value: ValueOut | None
    category_percent: Decimal | None
    portfolio_percent: Decimal | None
    performance: PerformanceOut | None = None  # manually valued assets only


class CategoryTotal(Output):
    category_id: int
    total: ValueOut
    percent: Decimal | None


class PortfolioOut(Output):
    total: ValueOut
    fx_rate: FxRateOut | None
    quotes_at: datetime | None
    missing_price: int  # assets with a position that were left out of the totals
    categories: list[CategoryTotal]
    rows: list[RowOut]


class FailureOut(Output):
    ticker: str
    reason: FailureReason


class RefreshOut(Output):
    updated_at: datetime | None
    failures: list[FailureOut]


class TickerOut(Output):
    ticker: str
    name: str | None
    kind: str | None
    price: Decimal
    currency: str
