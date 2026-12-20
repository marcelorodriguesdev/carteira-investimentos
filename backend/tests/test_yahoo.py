import time
from datetime import datetime
from decimal import Decimal

import pandas as pd
import pytest
from yfinance.exceptions import YFPricesMissingError, YFRateLimitError

from app.market import yahoo
from app.market.base import FailureReason
from app.market.yahoo import YahooProvider


class FakeSource:
    """Mimics yfinance.Ticker with the formats seen on the real Yahoo."""

    responses: dict = {}

    def __init__(self, ticker):
        self.response = self.responses[ticker]

    def history(self, **_):
        if callable(self.response):
            self.response()
        closes, self.history_metadata = self.response
        dates = pd.date_range(datetime(2026, 12, 14), periods=len(closes))
        return pd.DataFrame({"Close": closes}, index=dates)


@pytest.fixture
def responses(monkeypatch):
    monkeypatch.setattr(yahoo.yf, "Ticker", FakeSource)
    monkeypatch.setattr(FakeSource, "responses", {})
    return FakeSource.responses


def raise_error(error):
    def stock():
        raise error

    return stock


def test_converts_without_float_noise(responses):
    target = {"currency": "USD", "regularMarketPrice": 670.7, "longName": "VOO ETF", "instrumentType": "ETF"}
    responses["VOO"] = ([639.0, 660.9500122070312, float("nan"), 670.7000122070312], target)
    data = YahooProvider().quotes(["VOO"])["VOO"]
    assert (data.price, data.previous_close) == (Decimal("670.7"), Decimal("660.95"))
    assert (data.currency, data.name) == ("USD", "VOO ETF")


def test_one_ticker_failure_does_not_affect_others(responses):
    responses |= {
        "OK": ([1.0], {"currency": "USD", "regularMarketPrice": 2.5}),
        "SUMIU": raise_error(YFPricesMissingError("SUMIU", "")),
        "LIMITE": raise_error(YFRateLimitError()),
        "REDE": raise_error(ConnectionError()),
        "VAZIO": ([], {}),
    }
    result = YahooProvider().quotes([*responses, "A B/C"])
    assert result.pop("OK").price == Decimal("2.5")
    assert result == {
        "SUMIU": FailureReason.NOT_FOUND,
        "LIMITE": FailureReason.UNAVAILABLE,
        "REDE": FailureReason.UNAVAILABLE,
        "VAZIO": FailureReason.NOT_FOUND,
        "A B/C": FailureReason.NOT_FOUND,
    }


def test_respects_total_timeout(responses):
    responses["LENTO"] = lambda: time.sleep(0.5)
    start = time.monotonic()
    assert YahooProvider(total_timeout=0.05).quotes(["LENTO"]) == {"LENTO": FailureReason.UNAVAILABLE}
    assert time.monotonic() - start < 0.4


# Fundamentals

YEARS = [pd.Timestamp(f"{year}-12-31") for year in (2025, 2024, 2023, 2022, 2021)]


def company(scale=1.0, **info):
    """EPS from 1 to 4, price 20 and equity of 1000 (in the statement currency, `scale`)."""

    class Source:
        income_stmt = pd.DataFrame(
            [[400 * scale, 300 * scale, 200 * scale, 100 * scale, float("nan")],
             [4 * scale, 3 * scale, 2 * scale, 1 * scale, float("nan")]],
            index=["Net Income", "Diluted EPS"], columns=YEARS,
        )
        balance_sheet = pd.DataFrame([[1000 * scale] * 5], index=["Stockholders Equity"], columns=YEARS)

        def __init__(self, _):
            self.info = {
                "quoteType": "EQUITY", "industry": "Steel", "trailingEps": 4.0, "returnOnEquity": 0.4,
                "debtToEquity": 84.286, "trailingPE": 5, "priceToBook": 2, "marketCap": 2000, "pegRatio": 0.9,
                "fiftyTwoWeekHigh": 30, "twoHundredDayAverage": 22,
            } | info

        def history(self, **_):
            dates = pd.date_range("2021-01-01", "2026-12-01", freq="MS")
            return pd.DataFrame({"Close": [20.0] * len(dates)}, index=dates)

    return Source


def fundamentals(monkeypatch, source):
    monkeypatch.setattr(yahoo.yf, "Ticker", source)
    return YahooProvider().fundamentals(["X"])["X"]


def test_company_fundamentals(monkeypatch):
    f = fundamentals(monkeypatch, company())
    assert f.debt_to_equity == Decimal("0.84286")
    assert f.yearly_roe == tuple(Decimal(v) for v in ("0.1", "0.2", "0.3", "0.4"))
    assert f.earnings_growth == Decimal("0.58740105") and f.growth_years == 1  # 4^(1/3) - 1
    assert f.historical_pe == Decimal("8.3333333")  # median of 20, 10, 6.67 and 5
    assert not f.loss and not f.financial


def test_statement_in_other_currency_has_no_historical_pe(monkeypatch):
    f = fundamentals(monkeypatch, company(scale=1 / 5.5))
    assert f.historical_pe is None
    assert f.yearly_roe[-1] == Decimal("0.4")  # ratios within the same statement stay valid


def test_etf_fundamentals_only_have_price_references(monkeypatch):
    f = fundamentals(monkeypatch, company(quoteType="ETF"))
    assert (f.high_52w, f.avg_200d, f.pe, f.roe) == (30, 22, None, None)


def test_partial_and_unavailable_fundamentals(monkeypatch):
    f = fundamentals(monkeypatch, company(trailingEps=-1, trailingPE="Infinity", industry="Banks - Regional"))
    assert f.loss and f.pe is None and f.financial

    class NoNetwork:
        def __init__(self, _): ...

        @property
        def info(self):
            raise ConnectionError

    assert fundamentals(monkeypatch, NoNetwork) == FailureReason.UNAVAILABLE
