from dataclasses import dataclass, field
from datetime import datetime, timedelta
from threading import Lock

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.errors import DomainError
from app.market.base import FX_TICKER, QuoteData, MarketDataProvider, FailureReason
from app.models import Asset, Quote
from app.models.enums import PricingMode, Currency
from app.services import cash_flows, snapshots
from app.types import now

MAX_AGE = timedelta(minutes=15)

_one_at_a_time = Lock()


@dataclass
class RefreshResult:
    updated_at: datetime | None
    failures: list[dict] = field(default_factory=list)


def _save(session: Session, data: QuoteData) -> bool:
    """Saves to the cache. Rejects currencies the app does not handle."""
    if data.currency not in list(Currency):
        return False
    session.merge(
        Quote(
            ticker=data.ticker, price=data.price, currency=Currency(data.currency),
            previous_close=data.previous_close, updated_at=now(),
        )
    )
    return True


def refresh(session: Session, provider: MarketDataProvider, force: bool) -> RefreshResult:
    """Renews what expired. If the source fails, the saved price stays valid."""
    with _one_at_a_time:  # two open tabs do not double the requests to Yahoo
        in_use = {
            FX_TICKER,
            *session.scalars(
                select(Asset.ticker).where(
                    Asset.pricing_mode == PricingMode.MARKET, Asset.archived_at.is_(None)
                )
            ),
        }
        saved = {c.ticker: c for c in session.scalars(select(Quote).where(Quote.ticker.in_(in_use)))}
        limit = now() - MAX_AGE
        expired = sorted(
            t for t in in_use if force or t not in saved or saved[t].updated_at <= limit
        )
        failures = []
        for ticker, result in provider.quotes(expired).items():
            if isinstance(result, FailureReason):
                failures.append({"ticker": ticker, "reason": result})
            elif not _save(session, result):
                failures.append({"ticker": ticker, "reason": FailureReason.NOT_FOUND})
        session.flush()
        cash_flows.record_pending(session)
        snapshots.record(session)
        session.commit()
        latest = max(
            session.scalars(select(Quote.updated_at).where(Quote.ticker.in_(in_use))), default=None
        )
        return RefreshResult(latest, failures)


def lookup(session: Session, provider: MarketDataProvider, ticker: str, currency: Currency) -> QuoteData:
    """Checks a ticker on Yahoo during registration."""
    result = provider.quotes([ticker])[ticker]
    if result == FailureReason.UNAVAILABLE:
        raise DomainError("O Yahoo não respondeu agora. Tente de novo em instantes", 503)
    if result == FailureReason.NOT_FOUND:
        raise DomainError(f"Não encontrei {ticker} no Yahoo", 404)
    _check_currency(ticker, result.currency, currency)
    _save(session, result)
    return result


def _check_currency(ticker: str, quoted: str, expected: Currency) -> None:
    if quoted != expected:
        raise DomainError(f"{ticker} é cotado em {quoted}, mas esta categoria usa {expected}")


def require_ticker(
    session: Session, provider: MarketDataProvider, ticker: str, currency: Currency,
    has_manual_price: bool, accept_no_answer: bool,
) -> None:
    """Validates the ticker on save. With a manual price, Yahoo does not need to know it."""
    saved = session.get(Quote, ticker)
    if saved is not None:
        _check_currency(ticker, saved.currency, currency)
        return
    try:
        lookup(session, provider, ticker, currency)
    except DomainError as error:
        no_answer = error.status == 503 and (accept_no_answer or has_manual_price)
        unknown = error.status == 404 and has_manual_price
        if not (no_answer or unknown):
            raise
