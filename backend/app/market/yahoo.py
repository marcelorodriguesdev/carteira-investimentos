import logging
import math
import re
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, wait
from decimal import Decimal
from statistics import median

import yfinance as yf
from yfinance.exceptions import YFTickerMissingError

from app.domain.fundamentals import Fundamentals
from app.market.base import QuoteData, FailureReason

log = logging.getLogger(__name__)
logging.getLogger("yfinance").setLevel(logging.CRITICAL)
# Without this, "unknown ticker" and "no internet" become the same empty answer.
yf.config.debug.hide_exceptions = False

VALID_TICKER = re.compile(r"[A-Z0-9^][A-Z0-9.=^-]{0,23}")


def _decimal(value, digits: int | None = None) -> Decimal | None:
    """Converts through text, so 670.7 does not become 670.70000000000004547."""
    if value is None:
        return None
    number_text = float(value)
    if not math.isfinite(number_text) or number_text <= 0:
        return None
    return Decimal(f"{number_text:.{digits}g}" if digits else repr(number_text))


def _metric(value) -> Decimal | None:
    """Metrics can be negative, unlike prices."""
    try:
        number_text = float(value)
    except (TypeError, ValueError):
        return None
    return Decimal(f"{number_text:.8g}") if math.isfinite(number_text) else None


def _positive(value) -> Decimal | None:
    number_text = _metric(value)
    return number_text if number_text is not None and number_text > 0 else None


def _by_year(table, row: str) -> dict:
    """One statement line, oldest year to newest, without empty years."""
    if table is None or row not in table.index:
        return {}
    return {data: float(v) for data, v in sorted(table.loc[row].items()) if math.isfinite(float(v))}


def _annual_growth(net_incomes: list[float]) -> Decimal | None:
    """Compound rate. Starting from a loss, no rate makes sense."""
    if len(net_incomes) < 3 or net_incomes[0] <= 0:
        return None
    if net_incomes[-1] <= 0:
        return Decimal(-1)
    return _metric((net_incomes[-1] / net_incomes[0]) ** (1 / (len(net_incomes) - 1)) - 1)


def _same_currency(info: dict, equities: list[float]) -> bool:
    """Yahoo serves Petrobras and Vale statements in dollars without saying so.

    Compares the statement equity with the one implied by P/B, which follows the share currency.
    """
    market_cap, pb = _positive(info.get("marketCap")), _positive(info.get("priceToBook"))
    if not equities or not market_cap or not pb:
        return False
    return 0.4 <= equities[-1] / float(market_cap / pb) <= 2.5


class YahooProvider:
    def __init__(self, timeout_per_ticker: int = 8, total_timeout: int = 20, workers: int = 8):
        self.timeout_per_ticker = timeout_per_ticker
        self.total_timeout = total_timeout
        self.workers = workers

    def quotes(self, tickers: list[str]) -> dict[str, QuoteData | FailureReason]:
        # One request per ticker, in parallel: that is what brings currency and name with the price.
        return self._in_parallel(self._fetch, tickers, self.total_timeout)

    def fundamentals(self, tickers: list[str]) -> dict[str, Fundamentals | FailureReason]:
        return self._in_parallel(self._fetch_fundamentals, tickers, self.total_timeout + 10)

    def _in_parallel(self, function: Callable, tickers: list[str], total_timeout: int) -> dict:
        if not tickers:
            return {}
        executor = ThreadPoolExecutor(self.workers)
        tasks = {executor.submit(function, t): t for t in dict.fromkeys(tickers)}
        done, _ = wait(tasks, timeout=total_timeout)
        executor.shutdown(wait=False, cancel_futures=True)
        return {
            ticker: scheduler.result() if scheduler in done else FailureReason.UNAVAILABLE
            for scheduler, ticker in tasks.items()
        }

    def _fetch(self, ticker: str) -> QuoteData | FailureReason:
        if not VALID_TICKER.fullmatch(ticker):
            return FailureReason.NOT_FOUND
        try:
            source = yf.Ticker(ticker)
            history = source.history(period="5d", auto_adjust=False, timeout=self.timeout_per_ticker)
            data = source.history_metadata
            closes = history["Close"].dropna()
            price = _decimal(data.get("regularMarketPrice"))
            if price is None and len(closes):
                price = _decimal(closes.iloc[-1], 7)
            currency = data.get("currency")
            if price is None or not currency:
                return FailureReason.NOT_FOUND
            return QuoteData(
                ticker=ticker,
                price=price,
                currency=currency,
                # The last row is the current session; the one before, the reference close.
                # Yahoo sends float32, with 7 reliable digits.
                previous_close=_decimal(closes.iloc[-2], 7) if len(closes) > 1 else None,
                name=data.get("longName") or data.get("shortName"),
                kind=data.get("instrumentType"),
            )
        except YFTickerMissingError:
            return FailureReason.NOT_FOUND
        except Exception as error:  # network, rate limit or unexpected response
            log.warning("Yahoo failed for %s: %s", ticker, type(error).__name__)
            return FailureReason.UNAVAILABLE

    def _fetch_fundamentals(self, ticker: str) -> Fundamentals | FailureReason:
        if not VALID_TICKER.fullmatch(ticker):
            return FailureReason.NOT_FOUND
        try:
            source = yf.Ticker(ticker)
            info = source.info or {}
            references = {
                "high_52w": _positive(info.get("fiftyTwoWeekHigh")),
                "avg_200d": _positive(info.get("twoHundredDayAverage")),
            }
            if info.get("quoteType") != "EQUITY":
                return Fundamentals(**references) if any(references.values()) else FailureReason.NOT_FOUND
            debt = _metric(info.get("debtToEquity"))
            eps = _metric(info.get("trailingEps"))
            return Fundamentals(
                financial=(info.get("industry") or "").startswith(("Banks", "Insurance")),
                loss=eps is not None and eps < 0,
                roe=_metric(info.get("returnOnEquity")),
                debt_to_equity=None if debt is None else debt / 100,
                net_margin=_metric(info.get("profitMargins")),
                free_cash_flow=_metric(info.get("freeCashflow")),
                pe=_positive(info.get("trailingPE")),
                pb=_metric(info.get("priceToBook")),
                peg=_positive(info.get("pegRatio")) or _positive(info.get("trailingPegRatio")),
                **references,
                **self._company_history(source, ticker, info),
            )
        except Exception as error:
            if getattr(getattr(error, "response", None), "status_code", None) == 404:
                return FailureReason.NOT_FOUND
            log.warning("Fundamentals failed for %s: %s", ticker, type(error).__name__)
            return FailureReason.UNAVAILABLE

    def _company_history(self, source, ticker: str, info: dict) -> dict:
        """What depends on the annual statements. Without them, the current metrics still work."""
        growth = _metric(info.get("earningsGrowth"))
        try:
            result, balance = source.income_stmt, source.balance_sheet
            net_incomes = _by_year(result, "Net Income")
            equities = _by_year(balance, "Stockholders Equity")
            yearly = list(net_incomes.values())
            changes = list(zip(yearly, yearly[1:], strict=False))
            annual = _annual_growth(yearly)
            return {
                "yearly_roe": tuple(
                    _metric(net_income / equities[year])
                    for year, net_income in net_incomes.items()
                    if equities.get(year, 0) > 0
                ),
                "earnings_growth": growth if annual is None else annual,
                "growth_years": _metric(sum(b > a for a, b in changes) / len(changes))
                if len(changes) >= 2
                else None,
                "historical_pe": self._historical_pe(source, _by_year(result, "Diluted EPS"))
                if _same_currency(info, list(equities.values()))
                else None,
            }
        except Exception as error:
            log.warning("Statements unavailable for %s: %s", ticker, type(error).__name__)
            return {"earnings_growth": growth}

    def _historical_pe(self, source, eps_by_year: dict) -> Decimal | None:
        """Median P/E at the end of each fiscal year."""
        if len(eps_by_year) < 3:
            return None
        monthly = source.history(period="5y", interval="1mo", auto_adjust=False, timeout=self.timeout_per_ticker)
        closes = {(d.year, d.month): float(v) for d, v in monthly["Close"].dropna().items()}
        ratios = [
            closes[year.year, year.month] / eps
            for year, eps in eps_by_year.items()
            if eps > 0 and (year.year, year.month) in closes
        ]
        return _metric(median(ratios)) if len(ratios) >= 3 else None
