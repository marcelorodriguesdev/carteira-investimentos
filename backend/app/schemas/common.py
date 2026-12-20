from decimal import Decimal
from typing import Annotated, Any

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints


def _reject_float(value: Any) -> Any:
    if isinstance(value, (float, bool)):
        raise ValueError("Envie números decimais como texto")
    return value


DecimalText = Annotated[Decimal, BeforeValidator(_reject_float)]
# The caps make sure quantity × price × FX rate fits in the money columns.
Money = Annotated[DecimalText, Field(ge=0, le=10**12, max_digits=20, decimal_places=2)]
Quantity = Annotated[DecimalText, Field(ge=0, le=10**10, max_digits=30, decimal_places=12)]

Price = Annotated[DecimalText, Field(gt=0, le=10**7, max_digits=24, decimal_places=10)]


def text(maximum: int):
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=maximum)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Output(BaseModel):
    model_config = ConfigDict(from_attributes=True)
