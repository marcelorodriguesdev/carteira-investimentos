from datetime import date, timedelta
from decimal import Decimal as D

import pytest
from sqlalchemy import func, select

from app import scheduler
from app.domain.currency import ZERO, Value
from app.domain.returns import calculate
from app.models import Snapshot
from app.services import snapshots
from tests.test_portfolio import BR_STOCKS, api, refresh, create, update, manual, market  # noqa: F401

TODAY = date(2026, 3, 10)


@pytest.fixture
def clock(monkeypatch):
    """Controls the snapshot day without touching the real instant of the cash flows."""
    day = [TODAY]
    monkeypatch.setattr(snapshots, "today", lambda: day[0])

    def go_to(new_value):
        day[0] = new_value

    return go_to


def overview(api):  # noqa: F811
    response = api.get("/api/overview")
    assert response.status_code == 200, response.text
    return response.json()


def gain(api, period):  # noqa: F811
    v = overview(api)["changes"][period]
    return v["gain"]["brl"], v["percent"]["brl"], v["growth"]["brl"]


# Calculation


def v(brl, usd="0"):
    return Value(D(brl), D(usd))


def test_calculation_discounts_contributions_and_withdrawals():
    assert calculate(v("1600"), v("1000"), v("500")).gain.brl == 100
    assert calculate(v("1600"), v("1000"), v("500")).percent_brl == D("6.67")
    assert calculate(v("850"), v("1000"), v("-200")).gain.brl == 50
    # The withdrawal does not lower the base: the 1000 were invested.
    assert calculate(v("850"), v("1000"), v("-200")).percent_brl == D("5.00")


def test_calculation_without_base_or_fx_rate():
    assert calculate(ZERO, ZERO, ZERO).percent_brl is None
    without_fx_rate = calculate(Value(D(10), None), ZERO, v("10"))
    assert without_fx_rate.gain == Value(D(0), None) and without_fx_rate.percent_usd is None


# Snapshots


def test_one_snapshot_per_day_always_updated(api, session, provider, clock):  # noqa: F811
    refresh(api)
    assert overview(api)["history"] == []  # an empty portfolio does not start the history
    create(api, market())
    provider.set_quote("VOO", "700")
    refresh(api, force=True)
    clock(TODAY + timedelta(days=1))
    refresh(api, force=True)
    assert overview(api)["history"] == [
        {"data": "2026-03-10", "brl": "7000.00", "usd": "1400.00"},
        {"data": "2026-03-11", "brl": "7000.00", "usd": "1400.00"},
    ]
    snapshot = session.scalar(select(Snapshot))
    assert {c.category_id: c.total_brl for c in snapshot.categories} == {1: 7000, 2: 0, 3: 0, 4: 0}


def test_no_snapshot_without_fx_rate(api, provider):  # noqa: F811
    provider.offline = True
    create(api, manual())
    refresh(api)
    body = overview(api)
    assert body["history"] == []
    assert body["changes"]["start"]["gain"] == {"brl": None, "usd": None}


def test_incomplete_snapshot_is_flagged(api, session, provider):  # noqa: F811
    refresh(api)
    provider.offline = True
    create(api, market())
    assert session.scalar(select(Snapshot)).incompleto


# Gain


def test_registration_is_not_gain(api, clock):  # noqa: F811
    refresh(api)
    create(api, market())
    for period in ("day", "month", "start"):
        assert gain(api, period) == ("0.00", "0.00", "6000.00")


def test_price_yields_contribution_does_not(api, provider, clock):  # noqa: F811
    refresh(api)
    asset = create(api, market())
    clock(TODAY + timedelta(days=1))
    provider.set_quote("VOO", "660")
    refresh(api, force=True)
    assert gain(api, "day") == ("600.00", "10.00", "600.00")
    api.put(f"/api/assets/{asset}", json=update(market(quantity="3")))
    assert gain(api, "day") == ("600.00", "6.45", "3900.00")
    assert gain(api, "start") == ("600.00", "6.45", "9900.00")


def test_change_after_last_snapshot_of_the_day(api, clock):  # noqa: F811
    """A cash flow on the base day must neither vanish nor count twice."""
    refresh(api)
    asset = create(api, manual())
    api.post(f"/api/assets/{asset}/values", json={"value": "5000", "is_flow": True})
    clock(TODAY + timedelta(days=1))
    refresh(api, force=True)
    assert gain(api, "day") == ("0.00", "0.00", "0.00")
    api.post(f"/api/assets/{asset}/values", json={"value": "5050"})
    assert gain(api, "day") == ("50.00", "1.00", "50.00")


def test_removing_asset_is_not_a_loss(api, clock):  # noqa: F811
    refresh(api)
    create(api, manual())
    asset = create(api, market())
    clock(TODAY + timedelta(days=1))
    api.delete(f"/api/assets/{asset}")
    assert gain(api, "day") == ("0.00", "0.00", "-6000.00")
    assert gain(api, "start")[0] == "0.00"


def test_undoing_contribution_next_day_is_not_a_loss(api, clock):  # noqa: F811
    refresh(api)
    url = f"/api/assets/{create(api, manual())}/values"
    api.post(url, json={"value": "4500", "is_flow": True})
    clock(TODAY + timedelta(days=1))
    api.delete(f"{url}/{api.get(url).json()[0]['id']}")
    assert gain(api, "day")[0] == gain(api, "start")[0] == "0.00"


def test_month_compares_with_previous_month_end(api, provider, clock):  # noqa: F811
    refresh(api)
    clock(date(2026, 2, 27))
    create(api, market())
    for day, price in [(date(2026, 3, 2), "630"), (date(2026, 3, 10), "660")]:
        clock(day)
        provider.set_quote("VOO", price)
        refresh(api, force=True)
    body = overview(api)["changes"]
    assert (body["month"]["since"], body["month"]["gain"]["brl"]) == ("2026-02-27", "600.00")
    assert (body["day"]["since"], body["day"]["gain"]["brl"]) == ("2026-03-02", "300.00")


def test_brl_gain_includes_fx(api, provider, clock):  # noqa: F811
    refresh(api)
    create(api, market())
    clock(TODAY + timedelta(days=1))
    provider.set_fx_rate("5.50")
    refresh(api, force=True)
    assert overview(api)["changes"]["day"]["gain"] == {"brl": "600.00", "usd": "0.00"}


# Summaries


def test_target_deviation(api):  # noqa: F811
    assert [c["deviation"] for c in overview(api)["categories"]] == [None] * 4
    refresh(api)
    create(api, market())
    create(api, manual())
    assert [c["deviation"] for c in overview(api)["categories"]] == ["25.00", "-20.00", "-5.00", "0.00"]


def test_gainers_and_losers_only_with_position(api, provider):  # noqa: F811
    provider.set_quote("VOO", "110", previous="100")
    provider.set_quote("IVV", "95", previous="100")
    provider.set_quote("QQQ", "200", previous="100")
    provider.set_quote("PETR4.SA", "40", "BRL", previous="40")
    create(api, market())
    create(api, market(name="IVV", ticker="IVV"))
    create(api, market(name="QQQ", ticker="QQQ", quantity="0", on_watchlist=True))
    create(api, market(name="Petro", ticker="PETR4", category_id=BR_STOCKS, subtype="stock"))
    body = overview(api)
    assert [(i["name"], i["percent"]) for i in body["gainers"]] == [("VOO", "10.00")]
    assert [(i["name"], i["percent"]) for i in body["losers"]] == [("IVV", "-5.00")]


def test_tags_add_up_even_with_asset_in_two(api):  # noqa: F811
    refresh(api)
    a, b = (api.post("/api/tags", json={"name": n}).json()["id"] for n in ("XP", "Inter"))
    create(api, manual(manual_value="100.01", tag_ids=[a, b]))
    create(api, manual(name="Sem tag", manual_value="99.99"))
    tags = overview(api)["tags"]
    assert tags[-1]["tag"] is None and tags[-1]["total"]["brl"] == "99.99"
    assert sum(D(t["total"]["brl"]) for t in tags) == D(200)


# Periodic task


def test_scheduler_records_and_survives_failures(api, session, provider, engine, monkeypatch):  # noqa: F811
    from sqlalchemy.orm import sessionmaker

    create(api, market())
    monkeypatch.setattr(scheduler, "session_factory", lambda: sessionmaker(engine))
    monkeypatch.setattr(scheduler, "get_provider", lambda: provider)
    scheduler._run()
    assert session.scalar(select(func.count()).select_from(Snapshot)) == 1
    monkeypatch.setattr(scheduler, "get_provider", lambda: None)
    session.delete(session.scalar(select(Snapshot)))
    session.commit()
    scheduler._run()  # broken provider: logs it without taking the server down
