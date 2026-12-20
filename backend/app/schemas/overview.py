from datetime import date, datetime
from decimal import Decimal

from app.schemas.portfolio import FxRateOut, CategoryTotal, ValueOut
from app.schemas.common import Output
from app.schemas.tags import TagOut


class ChangeOut(Output):
    since: date | None
    gain: ValueOut
    percent: ValueOut
    growth: ValueOut


class Changes(Output):
    day: ChangeOut
    month: ChangeOut
    start: ChangeOut


class CategoryDeviation(CategoryTotal):
    target: Decimal
    deviation: Decimal | None  # percentage points above (+) or below (−) the target


class Mover(Output):
    asset_id: int
    name: str
    ticker: str
    percent: Decimal


class TotalByTag(Output):
    tag: TagOut | None  # None groups the assets without a tag
    total: ValueOut
    percent: Decimal | None


class HistoryPoint(Output):
    data: date
    brl: Decimal
    usd: Decimal


class OverviewOut(Output):
    total: ValueOut
    fx_rate: FxRateOut | None
    quotes_at: datetime | None
    missing_price: int
    asset_count: int
    changes: Changes
    categories: list[CategoryDeviation]
    gainers: list[Mover]
    losers: list[Mover]
    tags: list[TotalByTag]
    history: list[HistoryPoint]
