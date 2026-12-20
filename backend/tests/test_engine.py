import random
from decimal import Decimal as D

import pytest
from pydantic import ValidationError

from app.domain.allocation import (
    Purchase, CategoryBalance, allocate_categories, calculate_purchase, buy_shares, distribute,
    distribute_with_minimum, split,
)
from app.domain.fundamentals import Fundamentals
from app.domain.parameters import Parameters
from app.domain.score import Candidate, goals_by_rating, interpolate, number_text, score_candidate

P = Parameters()


def allocate(contribution, *categories):
    balances = [CategoryBalance(i, D(m), D(v), e) for i, (m, v, e) in enumerate(categories)]
    return [a.value for a in allocate_categories(balances, D(contribution))]


# Categories


def test_contribution_follows_deficits():
    # future 2000; goals 1000/600/400; deficits 500/100/400
    assert allocate("1000", ("50", "500", True), ("30", "500", True), ("20", "0", True)) == [500, 100, 400]


def test_category_above_target_gets_nothing():
    assert allocate("100", ("50", "1000", True), ("50", "0", True)) == [0, 100]


def test_portfolio_on_target_follows_targets():
    assert allocate("100", ("70", "700", True), ("30", "300", True)) == [70, 30]


def test_empty_portfolio_follows_targets():
    assert allocate("1000", ("35", "0", True), ("60", "0", True), ("5", "0", True), ("0", "0", True)) == [
        350, 600, 50, 0,
    ]


def test_zero_target_never_receives():
    assert allocate("100", ("0", "0", True), ("100", "5000", True)) == [0, 100]
    assert allocate("100", ("0", "0", True), ("100", "0", False)) == [0, 0]


def test_category_without_asset_yields_its_share():
    assert allocate("100", ("50", "0", False), ("50", "0", True)) == [0, 100]
    # The only one with a deficit has no asset: the others split by target.
    assert allocate("90", ("40", "0", False), ("20", "900", True), ("40", "900", True)) == [0, 30, 60]


def test_one_cent_contribution():
    assert sum(allocate("0.01", ("50", "0", True), ("50", "0", True))) == D("0.01")


def test_targets_not_adding_to_100_still_distribute_everything():
    """Safeguard: the contribution would exceed the sum of the deficits."""
    assert allocate("1000", ("10", "0", True), ("10", "0", True)) == [500, 500]


def test_cents_always_add_up():
    rng = random.Random(7)
    for _ in range(300):
        n = rng.randint(1, 8)
        total = D(rng.randint(1, 10**7)) / 100
        weights = [D(rng.randint(0, 1000)) / 10 for _ in range(n)]
        assert sum(split(total, weights)) == total
        values = distribute(total, weights, D(40))
        assert sum(values) == total and min(values) >= 0
        assert sum(distribute_with_minimum(total, weights, D(40), D(10))) == total


# Assets


def test_distributes_by_score():
    assert distribute(D(100), [D(50), D(30), D(20)], D(100)) == [50, 30, 20]
    assert distribute(D(100), [], D(40)) == []


def test_per_asset_cap_passes_excess_on():
    assert distribute(D(100), [D(80), D(10), D(10)], D(40)) == [40, 30, 30]


@pytest.mark.parametrize(
    "scores,expected", [([90], [100]), ([90, 10], [75, 25]), ([60, 40], [60, 40]), ([0, 0], [50, 50])]
)
def test_cap_relaxes_with_few_assets(scores, expected):
    assert distribute(D(100), [D(s) for s in scores], D(40)) == expected


def test_small_contribution_is_not_scattered():
    assert distribute_with_minimum(D(15), [D(50), D(60), D(40)], D(40), D(10)) == [0, 15, 0]
    assert distribute_with_minimum(D(5), [D(50), D(60)], D(40), D(10)) == [0, 5]


# Whole shares


def test_whole_shares_use_the_leftover():
    shares, leftover = buy_shares([D(50), D(50)], [D(40), D(20)], D(100))
    assert (shares, leftover) == ([1, 3], D(0))


def test_too_expensive_shares_are_left_over():
    assert buy_shares([D(30)], [D(40)], D(40)) == ([0], D(30))
    assert buy_shares([], [], D(40)) == ([], D(0))


def test_leftover_respects_cap():
    shares, leftover = buy_shares([D(60), D(40)], [D(10), D(500)], D(40))
    assert (shares, leftover) == ([7, 0], D(30))  # 75% cap with two assets


def test_unsuggested_asset_gets_no_leftover():
    assert buy_shares([D(50), D(0)], [D(40), D(5)], D(40)) == ([1, 0], D(10))


def test_calculate_purchase():
    assert calculate_purchase(D(1000), D(100), D(5), False) == Purchase(D(1000), D(200), D(2))
    assert calculate_purchase(D(100), D("40.69"), None, True) == Purchase(D("81.38"), D("81.38"), D(2))
    assert calculate_purchase(D(100), None, None, False) == Purchase(D(100), D(100), None)
    assert calculate_purchase(D(10), D(3), None, False).quantity == D("3.33333333")


# Score

GOOD = Fundamentals(
    roe=D("0.22"), yearly_roe=(D("0.21"), D("0.22"), D("0.23")), debt_to_equity=D("0.3"),
    net_margin=D("0.2"), free_cash_flow=D(1), pe=D(12), pb=D(2), peg=D("0.8"),
    earnings_growth=D("0.15"), growth_years=D(1), high_52w=D(100), avg_200d=D(90),
)
BAD = Fundamentals(
    loss=True, roe=D("-0.1"), debt_to_equity=D(3), net_margin=D("-0.2"), free_cash_flow=D(-1),
    pb=D(6), earnings_growth=D("-0.3"), growth_years=D(0), high_52w=D(100), avg_200d=D(90),
)


def candidate(**extra):
    base = dict(kind="stock", price=D(82), rating=D(8), current_value=D(0), goal_value=D(100), fundamentals=GOOD)
    return Candidate(**base | extra)


def component(score, key):
    return next(c for c in score.components if c.key == key)


def test_interpolation():
    curve = [("0", 0), ("10", 100)]
    assert [interpolate(D(x), curve) for x in ("-5", "5", "20")] == [0, 50, 100]


def test_good_company_beats_bad_and_explains():
    good, bad = score_candidate(candidate(), P), score_candidate(candidate(fundamentals=BAD), P)
    assert good.points > 80 > 40 > bad.points
    assert good.highlights == ["PEG 0,8", "ROE 22%", "18% abaixo da máxima de 52 semanas", "nova posição", "nota 8"]
    assert not good.incomplete_data


def test_falling_knife_scores_nothing():
    score = score_candidate(candidate(fundamentals=BAD, price=D(30)), P)
    assert component(score, "em_baixa").points == 0
    assert "qualidade" in component(score, "em_baixa").warning
    without_floor = P.model_copy(update={"quality_floor": D(0)})
    assert component(score_candidate(candidate(fundamentals=BAD, price=D(30)), without_floor), "em_baixa").points == 100


def test_no_data_is_neutral_and_flagged():
    score = score_candidate(candidate(fundamentals=None), P)
    assert score.incomplete_data and not score.no_fundamentals
    assert component(score, "buffett").points == component(score, "lynch").points == 50


def test_missing_data_counts_as_neutral():
    score = score_candidate(candidate(fundamentals=Fundamentals(**{**GOOD.__dict__, "pb": None})), P)
    detail = next(d for d in component(score, "buffett").details if d.name == "P/VP")
    assert detail.points == 50 and score.incomplete_data


def test_bank_is_not_penalized_for_debt_and_cash():
    database = Fundamentals(**{**GOOD.__dict__, "financial": True, "debt_to_equity": None, "free_cash_flow": None})
    score = score_candidate(candidate(fundamentals=database), P)
    assert not score.incomplete_data
    assert [d.points for d in component(score, "buffett").details if "bancos" in d.text] == [None, None]


@pytest.mark.parametrize("peg,better_than", [("0.8", "1.5"), ("1.5", "2.5"), ("2.5", "3.5")])
def test_lower_peg_is_better(peg, better_than):
    def points(value):
        return component(score_candidate(candidate(fundamentals=Fundamentals(peg=D(value))), P), "lynch").points

    assert points(peg) > points(better_than)


def test_negative_equity_is_worst_case():
    negative = Fundamentals(**{**GOOD.__dict__, "debt_to_equity": D(-2), "pb": D(-3)})
    details = component(score_candidate(candidate(fundamentals=negative), P), "buffett").details
    assert [d.points for d in details if d.name in ("Dívida sobre patrimônio", "P/VP")] == [0, 0]


def test_pe_compared_with_own_history():
    def points(history):
        f = Fundamentals(**{**GOOD.__dict__, "pe": D(20), "historical_pe": D(history)})
        return component(score_candidate(candidate(fundamentals=f), P), "buffett").points

    assert points("30") > points("20") > points("12")


def test_etf_uses_only_drawdown_deficit_and_rating():
    prices = Fundamentals(high_52w=D(100), avg_200d=D(90))
    score = score_candidate(candidate(kind="etf", fundamentals=prices), P)
    assert score.no_fundamentals and not score.incomplete_data
    assert [c.key for c in score.components] == ["em_baixa", "deficit", "rating"]


def test_fixed_income_uses_only_deficit_and_rating():
    score = score_candidate(candidate(kind="fixed_income", price=None, fundamentals=None, current_value=D(50)), P)
    assert [c.key for c in score.components] == ["deficit", "rating"]
    assert score.points == ((50 * D(40) + 80 * D(30)) / 70).quantize(D("0.01"))
    assert not score.incomplete_data


def test_goals_by_rating():
    assert goals_by_rating(D(100), [D(10), None, D(5), D(0)]) == [50, 25, 25, 0]
    assert goals_by_rating(D(100), [D(0)]) == [0]


def test_numbers_in_portuguese():
    assert [number_text(D(v)) for v in ("1234.56", "10", "0.8", "100")] == ["1.234,6", "10", "0,8", "100"]
    assert number_text(D(100), 0) == "100"


def test_fundamentals_round_trip():
    assert Fundamentals.from_json({**GOOD.to_json(), "campo_antigo": 1}) == GOOD


@pytest.mark.parametrize(
    "data",
    [
        {"weight_buffett": 0, "weight_lynch": 0, "weight_drawdown": 0, "weight_deficit": 0, "weight_rating": 0},
        {"no_fundamentals_deficit": 0, "no_fundamentals_rating": 0},
        {"pe_cheap": 30, "pe_expensive": 10},
        {"max_concentration": 5},
    ],
)
def test_invalid_parameters(data):
    with pytest.raises(ValidationError):
        Parameters(**data)
