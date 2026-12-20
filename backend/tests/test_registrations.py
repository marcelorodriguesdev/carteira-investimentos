from decimal import Decimal

import pytest

from app.models import Contribution, ContributionItem, Asset
from scripts.seed import seed_categories


@pytest.fixture
def api(client, session, provider):
    for ticker, currency in [("AAPL", "USD"), ("BRK-B", "USD"), ("BTC-USD", "USD"), ("PETR4.SA", "BRL"), ("HGLG11.SA", "BRL")]:
        provider.set_quote(ticker, "10", currency)
    seed_categories(session)
    session.commit()
    return client


STOCKS, FIXED_INCOME, CRYPTO, BR_STOCKS = 1, 2, 3, 4


def market(**extra):
    return {
        "category_id": STOCKS, "name": "Apple", "ticker": "aapl", "subtype": "stock",
        "pricing_mode": "market", "quantity": "1.5",
    } | extra


def manual(**extra):
    return {
        "category_id": FIXED_INCOME, "name": "CDB", "subtype": "fixed_income",
        "pricing_mode": "manual", "manual_value": "1000.00",
    } | extra


def update(new_value, **extra):
    return {k: v for k, v in new_value.items() if k not in ("pricing_mode", "manual_value")} | extra


def create(api, data):
    response = api.post("/api/assets", json=data)
    assert response.status_code == 201, response.text
    return response.json()


# Targets


def targets(*values):
    return [{"category_id": i, "target_percent": v} for i, v in enumerate(values, 1)]


def test_saves_targets(api):
    assert api.put("/api/categories/targets", json=targets("33.33", "33.33", "33.34", "0")).status_code == 200
    assert [c["target_percent"] for c in api.get("/api/categories").json()] == ["33.33", "33.33", "33.34", "0.00"]


@pytest.mark.parametrize(
    "body",
    [
        targets("50", "49.99", "0", "0"),
        targets("50", "50"),
        targets("50", "50", "0", "0") + targets("50"),
        targets("110", "-10", "0", "0"),
        targets(50.5, 49.5, "0", "0"),
        targets("33.333", "66.667", "0", "0"),
    ],
)
def test_rejects_invalid_targets_without_changes(api, body):
    assert api.put("/api/categories/targets", json=body).status_code == 422
    assert [c["target_percent"] for c in api.get("/api/categories").json()] == ["35.00", "60.00", "5.00", "0.00"]


# Assets


def test_creates_market_asset(api):
    asset = create(api, market())
    assert (asset["ticker"], asset["currency"], Decimal(asset["quantity"])) == ("AAPL", "USD", Decimal("1.5"))


@pytest.mark.parametrize(
    "category,subtype,typed,expected",
    [
        (BR_STOCKS, "stock", "petr4", "PETR4.SA"),
        (BR_STOCKS, "fii", "HGLG11.SA", "HGLG11.SA"),
        (CRYPTO, "crypto", "btc", "BTC-USD"),
        (STOCKS, "stock", "brk-b", "BRK-B"),
    ],
)
def test_completes_ticker(api, category, subtype, typed, expected):
    asset = create(api, market(category_id=category, subtype=subtype, ticker=typed))
    assert asset["ticker"] == expected


@pytest.mark.parametrize(
    "data,status",
    [
        (market(ticker=None), 422),
        (market(subtype="crypto"), 422),
        (market(category_id=FIXED_INCOME, subtype="fixed_income"), 422),
        (market(category_id=99), 404),
        (market(tag_ids=[99]), 404),
        (market(on_watchlist=True), 422),
        (market(quantity="-1"), 422),
        (market(quantity=1.5), 422),
        (market(rating="11"), 422),
        (market(name="  "), 422),
        (market(manual_value="1"), 422),
        (manual(manual_value=None), 422),
        (manual(manual_value="1.001"), 422),
        (manual(manual_value="1" * 25), 422),
        (manual(ticker="X"), 422),
        (manual(on_watchlist=True), 422),
    ],
)
def test_rejects_invalid_asset(api, data, status):
    response = api.post("/api/assets", json=data)
    assert response.status_code == status
    assert isinstance(response.json()["detail"], str)
    assert api.get("/api/assets").json() == []


def test_rejects_duplicate_ticker(api):
    create(api, market())
    response = api.post("/api/assets", json=market(name="Outra", ticker="AAPL"))
    assert response.status_code == 409
    assert "Apple" in response.json()["detail"]


def test_updates_asset(api):
    asset = create(api, market())
    url = f"/api/assets/{asset['id']}"
    response = api.put(url, json=update(market(), name="Apple Inc.", quantity="2", rating="8"))
    assert response.status_code == 200
    assert (response.json()["name"], response.json()["rating"]) == ("Apple Inc.", "8.00")


def test_invalid_update_saves_nothing(api):
    asset = create(api, market())
    url = f"/api/assets/{asset['id']}"
    # Another currency: the quantity would change meaning.
    assert api.put(url, json=update(market(category_id=BR_STOCKS, name="Z"))).status_code == 422
    assert api.put(url, json=update(market(name="Z", tag_ids=[99]))).status_code == 404
    assert api.get("/api/assets").json() == [asset]


def test_watchlist_accepts_asset_without_position(api):
    assert create(api, market(quantity="0", on_watchlist=True))["on_watchlist"]


def test_removes_asset_without_history(api, session):
    asset = create(api, manual())
    assert api.delete(f"/api/assets/{asset['id']}").json() == {"result": "deleted"}
    assert session.get(Asset, asset["id"]) is None
    assert api.delete(f"/api/assets/{asset['id']}").status_code == 404


def test_archives_asset_with_contribution_and_frees_ticker(api, session):
    asset = create(api, market())
    one = Decimal(1)
    session.add(
        Contribution(
            idempotency_key="a", content_hash="b", total_brl=one, fx_rate_used=one,
            items=[ContributionItem(asset_id=asset["id"], amount_brl=one, native_amount=one)],
        )
    )
    session.commit()
    assert api.delete(f"/api/assets/{asset['id']}").json() == {"result": "archived"}
    assert api.get("/api/assets").json() == []
    assert session.get(Asset, asset["id"]).archived_at is not None
    create(api, market())


# Manual values


def test_value_history(api):
    url = f"/api/assets/{create(api, manual())['id']}/values"
    for value, is_flow in [("1010", False), ("1510", True), ("1400", True), ("1390", False)]:
        assert api.post(url, json={"value": value, "is_flow": is_flow}).status_code == 201
    assert [(v["value"], v["source"]) for v in api.get(url).json()] == [
        ("1390.00", "gain"), ("1400.00", "withdrawal"), ("1510.00", "contribution"),
        ("1010.00", "gain"), ("1000.00", "registration"),
    ]
    assert api.get("/api/assets").json()[0]["manual_value"] == "1390.00"


def test_flow_requires_change(api):
    url = f"/api/assets/{create(api, manual())['id']}/values"
    assert api.post(url, json={"value": "1000", "is_flow": True}).status_code == 422
    assert api.post(url, json={"value": "1000"}).status_code == 201


def test_undoes_only_last_update(api):
    url = f"/api/assets/{create(api, manual())['id']}/values"
    api.post(url, json={"value": "1100"})
    last, registration = api.get(url).json()
    assert api.delete(f"{url}/{registration['id']}").status_code == 409
    assert api.delete(f"{url}/{last['id']}").json()["manual_value"] == "1000.00"
    assert api.delete(f"{url}/{last['id']}").status_code == 409  # double click
    assert api.delete(f"{url}/{registration['id']}").status_code == 409


def test_manual_value_not_for_market_asset(api):
    url = f"/api/assets/{create(api, market())['id']}/values"
    assert api.post(url, json={"value": "1"}).status_code == 422


def test_updating_value_removes_from_watchlist(api):
    asset = create(api, manual(manual_value="0", on_watchlist=True))
    response = api.post(f"/api/assets/{asset['id']}/values", json={"value": "10", "is_flow": True})
    assert response.json()["on_watchlist"] is False


# Tags


def test_tag_lifecycle(api):
    xp = api.post("/api/tags", json={"name": " XP "}).json()
    inter = api.post("/api/tags", json={"name": "Inter"}).json()
    assert xp["name"] == "XP" and xp["color"] != inter["color"]
    assert api.post("/api/tags", json={"name": "xp"}).status_code == 409

    asset = create(api, manual(tag_ids=[xp["id"], inter["id"]]))
    assert {t["name"] for t in asset["tags"]} == {"XP", "Inter"}
    url = f"/api/tags/{xp['id']}"
    assert api.put(url, json={"name": "inter", "color": "pink"}).status_code == 409
    assert api.put(url, json={"name": "xp", "color": "pink"}).json()["color"] == "pink"
    assert [(t["name"], t["asset_count"]) for t in api.get("/api/tags").json()] == [("Inter", 1), ("xp", 1)]

    assert api.delete(url).status_code == 204
    assert [t["name"] for t in api.get("/api/assets").json()[0]["tags"]] == ["Inter"]


def test_rejects_post_another_site_could_send(api):
    """Without JSON in Content-Type the browser skips the origin check (CORS)."""
    response = api.post("/api/tags", content='{"nome":"X"}', headers={"content-type": "text/plain"})
    assert response.status_code == 422
