from collections import defaultdict
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.currency import ZERO, Value, percent, add_up
from app.domain.returns import calculate
from app.models import CashFlow, Snapshot
from app.services import portfolio, categories, snapshots

HIGHLIGHTS = 3


def _inflows(cash_flows: list[CashFlow], base: Snapshot | None) -> Value:
    """Adds what came in after the base. Compares the instant, not the day: a contribution made
    after the day's last snapshot was not in the recorded total yet."""
    return add_up(
        Value(f.amount_brl, f.amount_usd) for f in cash_flows if base is None or f.data > base.updated_at
    )


def _changes(session: Session, total: Value, has_fx_rate: bool) -> dict:
    cash_flows = list(session.scalars(select(CashFlow).order_by(CashFlow.data)))
    day = snapshots.today()
    bases = {
        "day": snapshots.last_before(session, day),
        "month": snapshots.last_before(session, day.replace(day=1)),
        # Every position came in through a cash flow, so the start is zero.
        "start": None,
    }
    start = cash_flows[0].data.astimezone(snapshots.TIMEZONE).date() if cash_flows else None
    result = {}
    for name, base in bases.items():
        base_value = Value(base.total_brl, base.total_usd) if base else ZERO
        # Without an FX rate the cash flows were not recorded yet: everything would look like gain.
        inflows = _inflows(cash_flows, base) if has_fx_rate else Value(None, None)
        change = calculate(total, base_value, inflows)
        result[name] = {
            "since": base.data if base else start,
            "gain": change.gain,
            "percent": Value(change.percent_brl, change.percent_usd),
            "growth": change.growth,
        }
    return result


def _movers(rows: list[dict]) -> tuple[list[dict], list[dict]]:
    """Biggest gainers and losers of the last session, among assets with a position."""
    items = []
    for row in rows:
        asset, change = row["asset"], row["session_change"]
        if asset.quantity and change:
            items.append({"asset_id": asset.id, "name": asset.name, "ticker": asset.ticker, "percent": change})
    items.sort(key=lambda i: i["percent"], reverse=True)
    gainers = [i for i in items if i["percent"] > 0][:HIGHLIGHTS]
    losers = [i for i in reversed(items) if i["percent"] < 0][:HIGHLIGHTS]
    return gainers, losers


def _split(value: Decimal | None, parts: int) -> list[Decimal | None]:
    """Splits evenly without losing cents."""
    if value is None:
        return [None] * parts
    integers, rest = divmod(int(value * 100), parts)
    return [Decimal(integers + (i < rest)) / 100 for i in range(parts)]


def _by_tag(rows: list[dict], total: Value) -> list[dict]:
    """An asset with several tags is split among them, so the total stays at 100%."""
    parts = defaultdict(list)
    tags = {}
    for row in rows:
        value = row["value"]
        if value is None or value == ZERO:
            continue
        of_asset = row["asset"].tags or [None]
        slices = zip(_split(value.brl, len(of_asset)), _split(value.usd, len(of_asset)), strict=True)
        for tag, (brl, usd) in zip(of_asset, slices, strict=True):
            key = tag.id if tag else None
            tags[key] = tag
            parts[key].append(Value(brl, usd))
    result = [
        {"tag": tags[key], "total": (total_sum := add_up(values)), "percent": percent(total_sum, total)}
        for key, values in parts.items()
    ]
    return sorted(result, key=lambda r: (r["tag"] is None, -(r["percent"] or 0)))


def build(session: Session) -> dict:
    data = portfolio.build(session)
    targets = {c.id: c.target_percent for c in categories.list_all(session)}
    gainers, losers = _movers(data["rows"])
    return {
        **{k: data[k] for k in ("total", "fx_rate", "quotes_at", "missing_price")},
        "asset_count": len(data["rows"]),
        "changes": _changes(session, data["total"], data["fx_rate"] is not None),
        "categories": [
            {
                **c,
                "target": targets[c["category_id"]],
                "deviation": None if c["percent"] is None else c["percent"] - targets[c["category_id"]],
            }
            for c in data["categories"]
        ],
        "gainers": gainers,
        "losers": losers,
        "tags": _by_tag(data["rows"], data["total"]),
        "history": [
            {"data": s.data, "brl": s.total_brl, "usd": s.total_usd} for s in snapshots.list_all(session)
        ],
    }
