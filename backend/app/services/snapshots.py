"""Daily picture of the portfolio, which feeds the chart and the gain."""

from datetime import date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from app.domain.currency import add_up
from app.models import Asset, Snapshot, SnapshotCategory
from app.services import categories
from app.services.pricing import Pricer
from app.types import now

TIMEZONE = ZoneInfo("America/Sao_Paulo")


def today() -> date:
    return datetime.now(TIMEZONE).date()


def record(session: Session) -> None:
    """Creates or updates today's snapshot. The last one of the day is what stays."""
    pricer = Pricer(session)
    if not pricer.fx_rate:
        return  # without an FX rate there is no total in both currencies
    assets = list(session.scalars(select(Asset).where(Asset.archived_at.is_(None))))
    if not assets and not session.scalar(select(exists().where(Snapshot.id.is_not(None)))):
        return  # history starts at the first asset, not at zero

    values = {a.id: pricer.value(a) for a in assets}
    known = [a for a in assets if values[a.id] is not None]
    total = add_up(values[a.id] for a in known)

    day = today()
    snapshot = session.scalar(select(Snapshot).where(Snapshot.data == day))
    if snapshot is None:
        snapshot = Snapshot(data=day)
        session.add(snapshot)
    snapshot.total_brl, snapshot.total_usd = total.brl, total.usd
    snapshot.fx_rate = pricer.fx_rate
    snapshot.incompleto = len(known) < len(assets)
    snapshot.updated_at = now()

    existing = {c.category_id: c for c in snapshot.categories}
    for category in categories.list_all(session):
        partial = add_up(values[a.id] for a in known if a.category_id == category.id)
        row = existing.get(category.id)
        if row is None:
            row = SnapshotCategory(category_id=category.id)
            snapshot.categories.append(row)
        row.total_brl, row.total_usd = partial.brl, partial.usd
    session.flush()


def last_before(session: Session, day: date) -> Snapshot | None:
    return session.scalar(select(Snapshot).where(Snapshot.data < day).order_by(Snapshot.data.desc()).limit(1))


def list_all(session: Session) -> list[Snapshot]:
    return list(session.scalars(select(Snapshot).order_by(Snapshot.data)))
