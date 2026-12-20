"""Contribution engine parameters, editable in Settings."""

from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, model_validator

Weight = Annotated[Decimal, Field(ge=0, le=100, decimal_places=0)]
Range = Annotated[Decimal, Field(gt=0, le=1000, decimal_places=2)]


class Parameters(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    # Stocks, which have fundamentals
    weight_buffett: Weight = Decimal(35)
    weight_lynch: Weight = Decimal(25)
    weight_drawdown: Weight = Decimal(15)
    weight_deficit: Weight = Decimal(10)
    weight_rating: Weight = Decimal(15)

    # ETFs, REITs, crypto and fixed income
    no_fundamentals_drawdown: Weight = Decimal(30)
    no_fundamentals_deficit: Weight = Decimal(40)
    no_fundamentals_rating: Weight = Decimal(30)

    # Below this floor, a stock's drop does not count as an opportunity.
    quality_floor: Weight = Decimal(60)
    max_concentration: Annotated[Decimal, Field(ge=10, le=100, decimal_places=0)] = Decimal(40)
    min_per_asset: Annotated[Decimal, Field(ge=0, le=100000, decimal_places=2)] = Decimal(10)
    whole_shares_b3: bool = True

    pe_cheap: Range = Decimal(10)
    pe_expensive: Range = Decimal(30)
    pb_cheap: Range = Decimal(1)
    pb_expensive: Range = Decimal(5)

    @model_validator(mode="after")
    def check(self):
        if not (self.weight_buffett + self.weight_lynch + self.weight_drawdown + self.weight_deficit + self.weight_rating):
            raise ValueError("Dê peso a pelo menos um critério das ações")
        # Fixed income does not use "drawdown", so the other two cannot both be zero.
        if not (self.no_fundamentals_deficit + self.no_fundamentals_rating):
            raise ValueError("Sem fundamentos, dê peso ao espaço até o alvo ou à nota")
        if self.pe_cheap >= self.pe_expensive or self.pb_cheap >= self.pb_expensive:
            raise ValueError("O limite barato precisa ser menor que o caro")
        return self
