from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal as D

import pytest
from sqlalchemy import func, select

from app.domain.fundamentals import Fundamentals
from app.models import Contribution, ContributionItem, Asset, CashFlow, Fundamental, ManualValue
from app.services import snapshots
from tests.test_portfolio import BR_STOCKS, api, refresh, create, update, age_quotes, manual, market  # noqa: F401
from tests.test_overview import TODAY, clock, gain  # noqa: F401

KEY = "chave-de-teste-0001"


def petr(**extra):
    return market(category_id=BR_STOCKS, name="Petrobras", ticker="PETR4.SA", subtype="stock", quantity="0", **extra)


def simulate(api, value="1000.00"):  # noqa: F811
    r = api.post("/api/contributions/simulate", json={"amount_brl": value})
    assert r.status_code == 200, r.text
    return r.json()


def targets(api, *values):  # noqa: F811
    body = [{"category_id": i, "target_percent": v} for i, v in enumerate(values, start=1)]
    r = api.put("/api/categories/targets", json=body)
    assert r.status_code == 200, r.text


def item(asset, value, price=None, **extra):
    return {"asset_id": asset, "amount_brl": value, "price": price} | extra


def confirm(api, *items, key=KEY, fx_rate="5.00"):  # noqa: F811
    return api.post("/api/contributions", json={"key": key, "fx_rate": fx_rate, "items": list(items)})


def undo(api, contribution):  # noqa: F811
    return api.post(f"/api/contributions/{contribution}/undo")


def positions(api):  # noqa: F811
    return {
        row["asset"]["name"]: D(row["asset"]["manual_value"] or row["asset"]["quantity"])
        for row in api.get("/api/portfolio").json()["rows"]
    }


@pytest.fixture
def portfolio(api):  # noqa: F811
    """VOO R$ 6,000 and CDB R$ 4,000, with the dollar at 5."""
    ids = {"VOO": create(api, market()), "CDB": create(api, manual())}
    refresh(api)
    return ids


# Simulation


def test_simulation_prioritizes_below_target(api, portfolio):  # noqa: F811
    body = simulate(api)
    # Stocks is already above target; Crypto is below, but has no asset.
    assert [(i["name"], i["amount_brl"]) for i in body["items"]] == [("CDB", "1000.00"), ("VOO", "0.00")]
    assert any("Cripto" in a for a in body["warnings"])
    assert body["unallocated"] == "0.00"
    assert body["items"][0]["reason"].startswith("Renda Fixa BR 20 p.p. abaixo da meta")
    fi = body["categories"][1]
    assert (fi["current_percent"], fi["percent_after"]) == ("40.00", "45.45")


def test_simulation_does_not_change_positions(api, portfolio):  # noqa: F811
    before = positions(api)
    simulate(api)
    assert positions(api) == before and api.get("/api/contributions").json() == []


def test_simulation_uses_whole_shares_and_shows_leftover(api, portfolio):  # noqa: F811
    create(api, petr())
    targets(api, "0", "0", "0", "100")
    body = simulate(api, "100.00")
    assert (body["items"][0]["quantity"], body["items"][0]["amount_brl"]) == ("2", "80.00")
    assert body["unallocated"] == "20.00"
    config = api.get("/api/settings/contribution").json()["current"] | {"whole_shares_b3": False}
    assert api.put("/api/settings/contribution", json=config).status_code == 200
    assert simulate(api, "100.00")["items"][0]["quantity"] == "2.50000000"


def test_fundamentals_feed_the_score_and_are_cached(api, session, provider):  # noqa: F811
    targets(api, "0", "0", "0", "100")
    create(api, petr())
    assert simulate(api)["items"][0]["incomplete_data"]
    provider.companies["PETR4.SA"] = Fundamentals(peg=D("0.8"), roe=D("0.22"))
    suggestion = simulate(api)["items"][0]
    assert "PEG 0,8; ROE 22%" in suggestion["reason"]
    assert suggestion["components"][0]["key"] == "buffett"
    provider.offline = True
    age_quotes(session, hours=1)
    assert "PEG 0,8" in simulate(api)["items"][0]["reason"]
    assert session.scalar(select(func.count()).select_from(Fundamental)) == 1


def test_zero_rating_is_not_suggested(api, portfolio):  # noqa: F811
    api.put(f"/api/assets/{portfolio['CDB']}", json=update(manual(), rating="0"))
    cdb = next(i for i in simulate(api)["items"] if i["name"] == "CDB")
    assert (cdb["amount_brl"], cdb["score"], cdb["reason"]) == ("0.00", None, "Nota 0, fora das sugestões")


def test_warns_without_assets(api):  # noqa: F811
    body = simulate(api)
    assert body["items"] == [] and body["unallocated"] == "1000.00"
    assert "Cadastre um ativo" in body["warnings"][-1]


def test_explains_without_fx_rate(api, provider):  # noqa: F811
    provider.offline = True
    r = api.post("/api/contributions/simulate", json={"amount_brl": "100"})
    assert r.status_code == 503 and "dólar" in r.json()["detail"]


@pytest.mark.parametrize("value", ["0", "-5", "1.001", 100.5, "abc"])
def test_invalid_value(api, value):  # noqa: F811
    assert api.post("/api/contributions/simulate", json={"amount_brl": value}).status_code == 422


# Review


def test_review_uses_entered_fx_rate(api, portfolio):  # noqa: F811
    body = {"fx_rate": "6.00", "items": [{"asset_id": portfolio["VOO"], "amount_brl": "3600.00"}]}
    r = api.post("/api/contributions/review", json=body).json()
    assert (r["items"][0]["native_amount"], D(r["items"][0]["quantity"])) == ("600.00", 1)
    assert r["total_brl"] == "3600.00"


def test_review_warns_when_short_of_one_share(api, portfolio):  # noqa: F811
    asset = create(api, petr())
    r = api.post("/api/contributions/review", json={"items": [{"asset_id": asset, "amount_brl": "39.99"}]}).json()
    assert r["items"] == [] and "não alcança uma cota" in r["warnings"][0]


# Confirmation


def test_confirm_updates_positions_flows_and_history(api, portfolio, session):  # noqa: F811
    r = confirm(api, item(portfolio["VOO"], "1500.00", "600", reason="porque sim"), item(portfolio["CDB"], "500.00"))
    assert r.status_code == 200, r.text
    assert r.json()["total_brl"] == "2000.00"
    assert positions(api) == {"VOO": D("2.5"), "CDB": D("4500")}
    assert api.get("/api/portfolio").json()["total"]["brl"] == "12000.00"
    cash_flows = session.scalars(select(CashFlow).where(CashFlow.contribution_id.is_not(None)).order_by(CashFlow.id))
    assert [(f.amount_brl, f.amount_usd) for f in cash_flows] == [(1500, 300), (500, 100)]
    history = api.get("/api/contributions").json()
    assert history[0]["can_undo"] and history[0]["items"][0]["reason"] == "porque sim"


def test_contribution_is_not_gain(api, portfolio, clock):  # noqa: F811
    clock(TODAY.replace(day=11))
    contribution = confirm(api, item(portfolio["VOO"], "1500.00", "600"), item(portfolio["CDB"], "500.00")).json()["id"]
    assert gain(api, "day")[0] == "0.00"
    undo(api, contribution)
    assert gain(api, "day")[0] == "0.00"


def test_fx_spread_shows_as_cost(api, portfolio, clock):  # noqa: F811
    clock(TODAY.replace(day=11))
    confirm(api, item(portfolio["VOO"], "3600.00", "600"), fx_rate="6.00")
    assert gain(api, "day")[0] == "-600.00"


def test_old_position_without_flow_enters_before_contribution(api, provider, session):  # noqa: F811
    """Registered without an FX rate: the contribution must not turn the old balance into profit."""
    asset = create(api, manual())
    session.query(CashFlow).delete()
    session.commit()
    refresh(api)
    session.query(CashFlow).delete()
    session.commit()
    confirm(api, item(asset, "500.00"))
    assert gain(api, "start")[0] == "0.00"


def test_double_click_records_once(api, portfolio, session):  # noqa: F811
    with ThreadPoolExecutor(5) as executor:
        responses = list(executor.map(lambda _: confirm(api, item(portfolio["CDB"], "500.00")), range(5)))
    assert {(r.status_code, r.json()["id"]) for r in responses} == {(200, 1)}
    assert positions(api)["CDB"] == 4500
    assert session.scalar(select(func.count()).select_from(Contribution)) == 1


def test_same_key_with_other_content_is_refused(api, portfolio):  # noqa: F811
    confirm(api, item(portfolio["CDB"], "500.00"))
    assert confirm(api, item(portfolio["CDB"], "500")).status_code == 200  # same amount, written differently
    assert confirm(api, item(portfolio["CDB"], "600.00")).status_code == 409
    assert positions(api)["CDB"] == 4500


def test_failure_midway_leaves_no_trace(api, portfolio, session, monkeypatch):  # noqa: F811
    def break_it(_):
        raise RuntimeError("queda")

    with monkeypatch.context() as m:
        m.setattr(snapshots, "record", break_it)
        with pytest.raises(RuntimeError):
            confirm(api, item(portfolio["VOO"], "1500.00", "600"), item(portfolio["CDB"], "500.00"))
    assert positions(api) == {"VOO": 2, "CDB": 4000}
    assert [session.scalar(select(func.count()).select_from(m)) for m in (Contribution, ContributionItem)] == [0, 0]
    assert session.scalar(select(func.count()).select_from(ManualValue)) == 1
    assert confirm(api, item(portfolio["CDB"], "500.00")).status_code == 200


def test_invalid_confirmation_records_nothing(api, portfolio):  # noqa: F811
    cdb, voo = portfolio["CDB"], portfolio["VOO"]
    assert confirm(api, item(cdb, "10"), item(cdb, "10")).status_code == 422
    assert confirm(api, item(cdb, "10"), item(999, "10")).status_code == 404
    assert confirm(api, item(cdb, "10"), item(voo, "10")).status_code == 409  # no price
    assert confirm(api).status_code == 422
    assert positions(api) == {"VOO": 2, "CDB": 4000} and api.get("/api/contributions").json() == []


def test_share_suggestion_confirms_same_quantity(api, portfolio, provider):  # noqa: F811
    """A price with a fraction of a cent must not lose a share when rounding."""
    provider.set_quote("PETR4.SA", "40.6947", "BRL")
    asset = create(api, petr())
    targets(api, "0", "0", "0", "100")
    suggested_value = simulate(api, "130.00")["items"][0]
    assert suggested_value["quantity"] == "3"
    reviewed = api.post(
        "/api/contributions/review", json={"items": [{"asset_id": asset, "amount_brl": suggested_value["amount_brl"]}]}
    ).json()["items"][0]
    assert reviewed["quantity"] == "3"
    assert confirm(api, item(asset, reviewed["entered_amount"], reviewed["price"])).status_code == 200
    assert positions(api)["Petrobras"] == 3


# Undo


def test_undo_restores_everything(api, portfolio, session):  # noqa: F811
    new_asset = create(api, petr(on_watchlist=True))
    contribution = confirm(
        api, item(portfolio["VOO"], "1500.00", "600"), item(portfolio["CDB"], "500.00"), item(new_asset, "80.00", "40")
    ).json()["id"]
    assert not session.get(Asset, new_asset).on_watchlist
    for _ in range(2):  # repeating does not undo again
        r = undo(api, contribution)
        assert r.status_code == 200 and r.json()["status"] == "undone"
    session.expire_all()
    assert positions(api) == {"VOO": 2, "CDB": 4000, "Petrobras": 0}
    assert session.get(Asset, new_asset).on_watchlist
    assert sum(f.amount_brl for f in session.scalars(select(CashFlow).where(CashFlow.contribution_id == contribution))) == 0
    assert not api.get("/api/contributions").json()[0]["can_undo"]


def test_only_last_can_be_undone(api, portfolio):  # noqa: F811
    first = confirm(api, item(portfolio["CDB"], "100.00")).json()["id"]
    second = confirm(api, item(portfolio["CDB"], "200.00"), key="outra-chave-0000002").json()["id"]
    assert undo(api, first).status_code == 409
    assert undo(api, second).status_code == 200
    assert undo(api, first).status_code == 200
    assert positions(api)["CDB"] == 4000


def test_undo_refused_if_manual_value_changed(api, portfolio):  # noqa: F811
    contribution = confirm(api, item(portfolio["VOO"], "1500.00", "600"), item(portfolio["CDB"], "500.00")).json()["id"]
    api.post(f"/api/assets/{portfolio['CDB']}/values", json={"value": "4600.00", "is_flow": False})
    r = undo(api, contribution)
    assert r.status_code == 409 and "CDB" in r.json()["detail"]
    assert positions(api) == {"VOO": D("2.5"), "CDB": 4600}


def test_undo_refused_if_sold_or_removed(api, portfolio):  # noqa: F811
    voo = portfolio["VOO"]
    contribution = confirm(api, item(voo, "1500.00", "600")).json()["id"]
    api.put(f"/api/assets/{voo}", json=update(market(), quantity="0.1"))
    assert undo(api, contribution).status_code == 409
    api.delete(f"/api/assets/{voo}")
    assert "removido" in undo(api, contribution).json()["detail"]


def test_value_from_contribution_only_leaves_by_undo(api, portfolio):  # noqa: F811
    cdb = portfolio["CDB"]
    confirm(api, item(cdb, "500.00"))
    last = api.get(f"/api/assets/{cdb}/values").json()[0]["id"]
    r = api.delete(f"/api/assets/{cdb}/values/{last}")
    assert r.status_code == 409 and "Desfaça o aporte" in r.json()["detail"]


# Settings


def test_settings(api):  # noqa: F811
    initial = api.get("/api/settings/contribution").json()
    assert initial["current"] == initial["default"] and initial["current"]["weight_buffett"] == "35"
    new_value = initial["current"] | {"weight_buffett": "50"}
    assert api.put("/api/settings/contribution", json=new_value).json()["current"]["weight_buffett"] == "50"
    assert api.get("/api/settings/contribution").json()["current"]["weight_buffett"] == "50"
    bad = initial["current"] | {"pe_cheap": "40"}
    assert "barato" in api.put("/api/settings/contribution", json=bad).json()["detail"]


# Targets within a category


def asset_targets(api, category, targets):  # noqa: F811
    body = [{"asset_id": a, "target_percent": v} for a, v in targets.items()]
    return api.put(f"/api/categories/{category}/asset-targets", json=body)


@pytest.fixture
def two_etfs(api, provider):  # noqa: F811
    """VOO US$ 100 and IVV US$ 100, both at US$ 10, with the dollar at 5. Stocks is the only target."""
    provider.set_quote("IVV", "10")
    provider.set_quote("VOO", "10")
    ids = {
        "VOO": create(api, market(quantity="10", rating="5")),
        "IVV": create(api, market(name="IVV", ticker="IVV", quantity="10", rating="10")),
    }
    targets(api, "100", "0", "0", "0")
    refresh(api)
    return ids


def test_asset_targets_steer_the_contribution(api, two_etfs):  # noqa: F811
    assert asset_targets(api, 1, {two_etfs["VOO"]: "70", two_etfs["IVV"]: "30"}).status_code == 204
    # Category R$ 1,000 + 1,000 → VOO goal 1,400 (has 500), IVV goal 600 (has 500).
    body = simulate(api, "1000.00")
    values = {i["name"]: D(i["amount_brl"]) for i in body["items"]}
    assert values == {"VOO": D("900.00"), "IVV": D("100.00")}
    rows = {r["asset"]["name"]: r["asset"]["category_target"] for r in api.get("/api/portfolio").json()["rows"]}
    assert rows == {"VOO": "70.00", "IVV": "30.00"}


def test_zero_or_missing_asset_target_gets_nothing(api, two_etfs, provider):  # noqa: F811
    asset_targets(api, 1, {two_etfs["VOO"]: "100", two_etfs["IVV"]: "0"})
    provider.set_quote("QQQ", "10")
    create(api, market(name="QQQ", ticker="QQQ", quantity="0"))
    refresh(api)
    body = simulate(api, "1000.00")
    values = {i["name"]: D(i["amount_brl"]) for i in body["items"]}
    assert values == {"VOO": D("1000.00")}
    assert any("QQQ" in w for w in body["warnings"])


def test_asset_targets_validation_and_reset(api, two_etfs):  # noqa: F811
    assert asset_targets(api, 1, {two_etfs["VOO"]: "70", two_etfs["IVV"]: "20"}).status_code == 422
    assert asset_targets(api, 1, {two_etfs["VOO"]: "100"}).status_code == 422
    assert asset_targets(api, 99, {}).status_code in (404, 422)
    asset_targets(api, 1, {two_etfs["VOO"]: "70", two_etfs["IVV"]: "30"})
    assert asset_targets(api, 1, {}).status_code == 204
    assert all(r["asset"]["category_target"] is None for r in api.get("/api/portfolio").json()["rows"])
