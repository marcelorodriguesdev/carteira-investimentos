from datetime import timedelta
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.models import Asset, Quote, CashFlow
from app.types import now
from scripts.seed import seed_categories

STOCKS, FIXED_INCOME, CRYPTO, BR_STOCKS = 1, 2, 3, 4


@pytest.fixture
def api(client, session, provider):
    seed_categories(session)
    session.commit()
    provider.set_fx_rate("5.00")
    provider.set_quote("VOO", "600")
    provider.set_quote("PETR4.SA", "40", "BRL")
    return client


def market(**extra):
    return {
        "category_id": STOCKS, "name": "VOO", "ticker": "VOO", "subtype": "etf",
        "pricing_mode": "market", "quantity": "2",
    } | extra


def manual(**extra):
    return {
        "category_id": FIXED_INCOME, "name": "CDB", "subtype": "fixed_income",
        "pricing_mode": "manual", "manual_value": "4000.00",
    } | extra


def update(new_value, **extra):
    return {k: v for k, v in new_value.items() if k not in ("pricing_mode", "manual_value")} | extra


def create(api, data):
    response = api.post("/api/assets", json=data)
    assert response.status_code == 201, response.text
    return response.json()["id"]


def refresh(api, force=False):
    response = api.post(f"/api/quotes/refresh?force={str(force).lower()}")
    assert response.status_code == 200, response.text
    return response.json()


def age_quotes(session, **time):
    for quote in session.scalars(select(Quote)):
        quote.updated_at = now() - timedelta(**time)
    session.commit()


def list_cash_flows(session):
    session.expire_all()
    return [(f.kind.value, f.amount_brl, f.amount_usd) for f in session.scalars(select(CashFlow).order_by(CashFlow.id))]


# Values


def test_portfolio_in_both_currencies(api):
    create(api, market())
    create(api, manual())
    refresh(api)
    body = api.get("/api/portfolio").json()
    assert body["total"] == {"brl": "10000.00", "usd": "2000.00"}
    assert [c["percent"] for c in body["categories"]] == ["60.00", "40.00", "0.00", "0.00"]
    cdb, voo = body["rows"]
    assert voo["value"] == {"brl": "6000.00", "usd": "1200.00"}
    assert (voo["category_percent"], voo["portfolio_percent"]) == ("100.00", "60.00")
    assert voo["price"]["source"] == "yahoo" and not voo["price"]["stale"]
    assert cdb["price"] is None and cdb["value"]["usd"] == "800.00"


def test_empty_portfolio(api):
    body = api.get("/api/portfolio").json()
    assert body["total"] == {"brl": "0.00", "usd": "0.00"}
    assert body["fx_rate"] is None and body["rows"] == []


def test_asset_without_price_is_left_out_and_reported(api, provider):
    provider.offline = True
    create(api, market())
    create(api, manual())
    body = api.get("/api/portfolio").json()
    assert body["missing_price"] == 1
    assert body["total"] == {"brl": "4000.00", "usd": None}
    assert body["rows"][1]["value"] is None


def test_manual_price_applies_until_removed(api):
    data = market(manual_price="500.5")
    asset = create(api, data)
    refresh(api)
    row = api.get("/api/portfolio").json()["rows"][0]
    assert row["price"]["source"] == "manual" and row["value"]["usd"] == "1001.00"
    assert api.put(f"/api/assets/{asset}", json=update(market())).status_code == 200
    assert api.get("/api/portfolio").json()["rows"][0]["value"]["usd"] == "1200.00"


# Cache


def test_fifteen_minute_cache(api, session, provider):
    create(api, market())
    refresh(api)
    provider.requests.clear()
    refresh(api)
    assert provider.requests == [[]]
    refresh(api, force=True)
    assert provider.requests[-1] == ["BRL=X", "VOO"]
    age_quotes(session, minutes=16)
    refresh(api)
    assert provider.requests[-1] == ["BRL=X", "VOO"]


def test_yahoo_offline_keeps_last_price(api, session, provider):
    create(api, market())
    refresh(api)
    age_quotes(session, hours=2)
    provider.offline = True
    failures = refresh(api)["failures"]
    assert {f["ticker"]: f["reason"] for f in failures} == {"BRL=X": "unavailable", "VOO": "unavailable"}
    body = api.get("/api/portfolio").json()
    assert body["total"]["brl"] == "6000.00"
    assert body["rows"][0]["price"]["stale"] and body["fx_rate"]["stale"]


# Ticker validation


def test_ticker_lookup(api, provider):
    response = api.get("/api/market/ticker", params={"ticker": "petr4", "category_id": BR_STOCKS})
    assert (response.json()["ticker"], response.json()["name"]) == ("PETR4.SA", "Nome PETR4.SA")
    url = "/api/market/ticker"
    assert api.get(url, params={"ticker": "nada", "category_id": STOCKS}).status_code == 404
    errada = api.get(url, params={"ticker": "petr4.sa", "category_id": STOCKS})
    assert errada.status_code == 422 and "BRL" in errada.json()["detail"]
    provider.offline = True
    assert api.get(url, params={"ticker": "VOO", "category_id": STOCKS}).status_code == 503


def test_registration_requires_known_ticker(api):
    assert api.post("/api/assets", json=market(ticker="NADA")).status_code == 404
    assert api.post("/api/assets", json=market(ticker="PETR4.SA")).status_code == 422
    assert api.get("/api/assets").json() == []
    create(api, market(ticker="NADA", manual_price="10"))


def test_unsupported_currency(api, provider):
    provider.set_quote("VOD.L", "123", "GBp")
    assert api.post("/api/assets", json=market(ticker="VOD.L")).status_code == 422


def test_does_not_move_position_to_unpriced_ticker(api, provider):
    asset = create(api, market())
    provider.offline = True
    assert api.put(f"/api/assets/{asset}", json=update(market(ticker="IVV"))).status_code == 503
    assert api.get("/api/assets").json()[0]["ticker"] == "VOO"


def test_keeps_manual_price_without_quote(api, provider):
    asset = create(api, market(ticker="NADA", manual_price="10"))
    assert api.put(f"/api/assets/{asset}", json=update(market(ticker="NADA"))).status_code == 409


# Cash flows


def test_registration_records_cash_flow_once_priced(api, session):
    create(api, market())
    create(api, market(name="Só olhando", ticker="PETR4", category_id=BR_STOCKS, subtype="stock", quantity="0"))
    assert list_cash_flows(session) == []  # no FX rate yet
    refresh(api)
    refresh(api, force=True)
    assert list_cash_flows(session) == [("registration", Decimal(6000), Decimal(1200))]


def test_only_position_change_is_a_flow(api, session, provider):
    refresh(api)
    asset = create(api, market())
    url = f"/api/assets/{asset}"
    provider.set_quote("VOO", "700")
    refresh(api, force=True)
    api.put(url, json=update(market(name="Outro nome", manual_price="650")))
    api.put(url, json=update(market()))
    assert len(list_cash_flows(session)) == 1
    api.put(url, json=update(market(quantity="3")))
    api.put(url, json=update(market(quantity="1")))
    assert list_cash_flows(session)[1:] == [
        ("adjustment", Decimal(3500), Decimal(700)), ("adjustment", Decimal(-7000), Decimal(-1400)),
    ]


def test_ticker_change_offsets_difference(api, session, provider):
    refresh(api)
    provider.set_quote("IVV", "610")
    asset = create(api, market())
    api.put(f"/api/assets/{asset}", json=update(market(ticker="IVV")))
    assert list_cash_flows(session)[-1] == ("adjustment", Decimal(100), Decimal(20))


def test_removal_archives_and_zeroes_flows(api, session):
    refresh(api)
    asset = create(api, market())
    assert api.delete(f"/api/assets/{asset}").json() == {"result": "archived"}
    assert sum(f[1] for f in list_cash_flows(session)) == 0
    assert api.get("/api/portfolio").json()["rows"] == []
    assert session.get(Asset, asset).archived_at


def test_manual_value_cash_flows(api, session):
    refresh(api)
    url = f"/api/assets/{create(api, manual())}/values"
    api.post(url, json={"value": "4100"})
    api.post(url, json={"value": "4600", "is_flow": True})
    api.post(url, json={"value": "4500", "is_flow": True})
    api.delete(f"{url}/{api.get(url).json()[0]['id']}")
    assert [(t, brl) for t, brl, _ in list_cash_flows(session)] == [
        ("registration", 4000), ("contribution", 500), ("withdrawal", -100), ("adjustment", 100),
    ]


def test_values_at_the_limit_do_not_break(api, provider):
    refresh(api)
    create(api, market(quantity="10000000000", manual_price="10000000"))
    assert api.get("/api/portfolio").json()["total"]["usd"] == "100000000000000000.00"


# Performance of manually valued assets


def performance(api, name="CDB"):  # noqa: F811
    rows = api.get("/api/portfolio").json()["rows"]
    return next(r for r in rows if r["asset"]["name"] == name)["performance"]


def test_performance_uses_applied_amount_and_date(api):  # noqa: F811
    from app.services import snapshots

    applied = snapshots.today() - timedelta(days=365)
    create(api, manual(invested_amount="3000.00", applied_at=applied.isoformat()))
    refresh(api)
    p = performance(api)
    assert (p["invested"], p["gain"], p["percent"]) == ("3000.00", "1000.00", "33.33")
    assert p["since"] == applied.isoformat()
    assert p["annual_percent"] == "33.33"


def test_performance_follows_value_updates_and_money_in(api):  # noqa: F811
    url = f"/api/assets/{create(api, manual())}/values"
    refresh(api)
    assert performance(api)["gain"] == "0.00"
    api.post(url, json={"value": "4400", "is_flow": False})  # gain
    p = performance(api)
    assert (p["invested"], p["gain"], p["percent"]) == ("4000.00", "400.00", "10.00")
    api.post(url, json={"value": "5400", "is_flow": True})  # R$ 1,000 more applied
    p = performance(api)
    assert (p["invested"], p["gain"], p["annual_percent"]) == ("5000.00", "400.00", None)


def test_market_assets_have_no_performance(api):  # noqa: F811
    create(api, market())
    refresh(api)
    assert performance(api, "VOO") is None


def test_applied_date_cannot_be_invalid(api):  # noqa: F811
    assert api.post("/api/assets", json=manual(applied_at="31/02/2025")).status_code == 422
    assert api.post("/api/assets", json=manual(applied_at="2999-01-01")).status_code == 422
