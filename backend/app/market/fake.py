from decimal import Decimal

from app.domain.fundamentals import Fundamentals
from app.market.base import FX_TICKER, QuoteData, FailureReason


class FakeProvider:
    """Price source for tests: no network, failures under control."""

    def __init__(self):
        self.data: dict[str, QuoteData] = {}
        self.companies: dict[str, Fundamentals] = {}
        self.offline = False
        self.requests: list[list[str]] = []

    def set_quote(self, ticker: str, price: str, currency: str = "USD", previous: str | None = None) -> None:
        self.data[ticker] = QuoteData(
            ticker, Decimal(price), currency, Decimal(previous) if previous else None, name=f"Nome {ticker}"
        )

    def set_fx_rate(self, value: str) -> None:
        self.set_quote(FX_TICKER, value, "BRL")

    def quotes(self, tickers: list[str]) -> dict[str, QuoteData | FailureReason]:
        self.requests.append(list(tickers))
        if self.offline:
            return dict.fromkeys(tickers, FailureReason.UNAVAILABLE)
        return {t: self.data.get(t, FailureReason.NOT_FOUND) for t in tickers}

    def fundamentals(self, tickers: list[str]) -> dict[str, Fundamentals | FailureReason]:
        if self.offline:
            return dict.fromkeys(tickers, FailureReason.UNAVAILABLE)
        return {t: self.companies.get(t, FailureReason.NOT_FOUND) for t in tickers}
