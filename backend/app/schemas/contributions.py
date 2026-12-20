from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import Field, StringConstraints

from app.domain.parameters import Parameters
from app.schemas.portfolio import FxRateOut
from app.schemas.common import DecimalText, Input, Price, Output
from app.models.enums import Currency, ContributionStatus

ContributionAmount = Annotated[DecimalText, Field(gt=0, le=10**10, max_digits=20, decimal_places=2)]
FxRate = Annotated[DecimalText, Field(gt=0, le=1000, max_digits=12, decimal_places=8)]


class SimulationIn(Input):
    amount_brl: ContributionAmount


class ItemAmount(Input):
    asset_id: int
    amount_brl: ContributionAmount


class ReviewIn(Input):
    fx_rate: FxRate | None = None
    items: Annotated[list[ItemAmount], Field(min_length=1, max_length=500)]


class NewItem(ItemAmount):
    price: Price | None  # what was shown in the review
    score: Annotated[DecimalText, Field(ge=0, le=100, decimal_places=2)] | None = None
    reason: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] = ""


class NewContribution(Input):
    key: Annotated[str, StringConstraints(min_length=16, max_length=64)]
    fx_rate: FxRate
    items: Annotated[list[NewItem], Field(min_length=1, max_length=500)]


class DetailOut(Output):
    name: str
    text: str
    points: Decimal | None


class ComponentOut(Output):
    key: str
    name: str
    weight: Decimal
    points: Decimal
    details: list[DetailOut]
    warning: str | None


class ItemBase(Output):
    asset_id: int
    name: str
    ticker: str | None
    currency: Currency
    price: Decimal | None
    amount_brl: Decimal
    native_amount: Decimal
    quantity: Decimal | None


class SimulatedItem(ItemBase):
    category_id: int
    whole_shares: bool
    reason: str
    score: Decimal | None
    components: list[ComponentOut]
    no_fundamentals: bool
    incomplete_data: bool


class SimulatedCategory(Output):
    category_id: int
    target: Decimal
    current_percent: Decimal
    percent_after: Decimal
    value: Decimal


class SimulationOut(Output):
    amount_brl: Decimal
    fx_rate: FxRateOut
    unallocated: Decimal
    categories: list[SimulatedCategory]
    items: list[SimulatedItem]
    warnings: list[str]


class ReviewedItem(ItemBase):
    entered_amount: Decimal


class ReviewOut(Output):
    fx_rate: Decimal
    total_brl: Decimal
    items: list[ReviewedItem]
    warnings: list[str]


class SavedItem(ItemBase):
    reason: str


class ContributionOut(Output):
    id: int
    data: datetime
    total_brl: Decimal
    fx_rate_used: Decimal
    status: ContributionStatus
    can_undo: bool
    items: list[SavedItem]


class SettingsOut(Output):
    current: Parameters
    default: Parameters
