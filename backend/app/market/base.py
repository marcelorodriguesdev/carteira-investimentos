from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from typing import Protocol

from app.domain.fundamentals import Fundamentals

FX_TICKER = "BRL=X"  # reais per dollar


class FailureReason(StrEnum):
    NOT_FOUND = "not_found"
    UNAVAILABLE = "unavailable"


@dataclass(frozen=True)
class QuoteData:
    ticker: str
    price: Decimal
    currency: str
    previous_close: Decimal | None = None
    name: str | None = None
    kind: str | None = None


class MarketDataProvider(Protocol):
    """Price source. To replace Yahoo, write another class with these methods."""

    def quotes(self, tickers: list[str]) -> dict[str, QuoteData | FailureReason]:
        """Returns one result per requested ticker and never raises."""
        ...

    def fundamentals(self, tickers: list[str]) -> dict[str, Fundamentals | FailureReason]:
        """Same contract. For ETFs and crypto, only the price references come back."""
        ...
