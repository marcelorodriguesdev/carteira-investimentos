"""Cache of company metrics. They change slowly, so they are valid for a day."""

from datetime import timedelta
from threading import Lock

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.fundamentals import Fundamentals
from app.market.base import MarketDataProvider, FailureReason
from app.models import Asset, Fundamental
from app.models.enums import PricingMode
from app.types import now

MAX_AGE = timedelta(hours=24)

_one_at_a_time = Lock()


def refresh(session: Session, provider: MarketDataProvider) -> None:
    """Renews what expired. If the source fails, the saved data stays valid."""
    with _one_at_a_time:
        in_use = set(
            session.scalars(
                select(Asset.ticker).where(
                    Asset.pricing_mode == PricingMode.MARKET, Asset.archived_at.is_(None)
                )
            )
        )
        limit = now() - MAX_AGE
        valid = set(session.scalars(select(Fundamental.ticker).where(Fundamental.updated_at > limit)))
        for ticker, result in provider.fundamentals(sorted(in_use - valid)).items():
            if not isinstance(result, FailureReason):
                session.merge(Fundamental(ticker=ticker, metrics=result.to_json(), updated_at=now()))
        session.commit()


def list_all(session: Session) -> dict[str, Fundamentals]:
    return {f.ticker: Fundamentals.from_json(f.metrics) for f in session.scalars(select(Fundamental))}
