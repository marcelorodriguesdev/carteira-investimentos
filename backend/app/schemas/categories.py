from decimal import Decimal
from typing import Annotated

from pydantic import Field

from app.schemas.common import DecimalText, Input, Output
from app.models.enums import Currency


class CategoryOut(Output):
    id: int
    slug: str
    name: str
    target_percent: Decimal
    base_currency: Currency
    color: str
    position: int


class AssetTargetIn(Input):
    asset_id: int
    target_percent: Annotated[DecimalText, Field(ge=0, le=100, decimal_places=2)]


class TargetIn(Input):
    category_id: int
    target_percent: Annotated[DecimalText, Field(ge=0, le=100, decimal_places=2)]
