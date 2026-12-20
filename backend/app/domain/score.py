"""Explainable 0-100 score, inspired by Warren Buffett and Peter Lynch. Pure functions."""

from collections.abc import Sequence
from dataclasses import dataclass, field
from decimal import Decimal

from app.domain.fundamentals import Fundamentals
from app.domain.parameters import Parameters

D = Decimal
NEUTRAL = D(50)
NEUTRAL_RATING = D(5)


@dataclass(frozen=True)
class Detail:
    name: str
    text: str
    points: Decimal | None  # None when the criterion does not apply


@dataclass(frozen=True)
class Component:
    key: str
    name: str
    weight: Decimal
    points: Decimal
    details: list[Detail] = field(default_factory=list)
    warning: str | None = None


@dataclass(frozen=True)
class Score:
    points: Decimal
    components: list[Component]
    no_fundamentals: bool
    incomplete_data: bool
    highlights: list[str]


@dataclass(frozen=True)
class Candidate:
    kind: str  # a Subtype value
    price: Decimal | None
    rating: Decimal | None
    current_value: Decimal
    goal_value: Decimal
    fundamentals: Fundamentals | None = None


def number_text(value: Decimal, places: int = 1) -> str:
    text = f"{value:,.{places}f}"
    if places:
        text = text.rstrip("0").rstrip(".")
    return text.replace(",", "_").replace(".", ",").replace("_", ".")


def percent_text(fraction: Decimal) -> str:
    return f"{number_text(fraction * 100, 0)}%"


def interpolate(x: Decimal, curve: Sequence[tuple[str | Decimal, int]]) -> Decimal:
    """Points on the curve: straight lines between vertices, flat beyond the ends."""
    points = [(D(a), D(b)) for a, b in curve]
    if x <= points[0][0]:
        return points[0][1]
    for (x0, y0), (x1, y1) in zip(points, points[1:], strict=False):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return points[-1][1]


def _mean(values: Sequence[Decimal]) -> Decimal:
    return sum(values, D(0)) / len(values) if values else NEUTRAL


class _Analysis:
    """Collects one style's criteria and notices what was missing."""

    def __init__(self):
        self.details: list[Detail] = []
        self.incompleto = False

    def measure(self, name: str, text: str, points: Decimal) -> None:
        self.details.append(Detail(name, text, points))

    def missing(self, name: str) -> None:
        self.incompleto = True
        self.details.append(Detail(name, "sem dado, conta como neutro", NEUTRAL))

    def not_applicable(self, name: str) -> None:
        self.details.append(Detail(name, "não se aplica a bancos e seguradoras", None))

    @property
    def points(self) -> Decimal:
        return _mean([d.points for d in self.details if d.points is not None])


def _debt(analysis: _Analysis, f: Fundamentals) -> None:
    name = "Dívida sobre patrimônio"
    if f.financial:
        analysis.not_applicable(name)
    elif f.debt_to_equity is None:
        analysis.missing(name)
    else:
        curve = [("0", 100), ("0.5", 80), ("1", 50), ("2", 0)]
        # Negative equity gives negative debt: it is the worst case, not the best.
        points = interpolate(f.debt_to_equity, curve) if f.debt_to_equity >= 0 else D(0)
        analysis.measure(name, percent_text(f.debt_to_equity), points)


def _buffett(f: Fundamentals, p: Parameters) -> _Analysis:
    a = _Analysis()

    yearly = f.yearly_roe if len(f.yearly_roe) >= 3 else ()
    roe = _mean(yearly) if yearly else f.roe
    if roe is None:
        a.missing("ROE")
    else:
        points = interpolate(roe, [("0", 0), ("0.10", 50), ("0.20", 100)])
        text = percent_text(roe)
        if yearly:
            good_years = sum(1 for r in yearly if r >= D("0.10"))
            points = points * D("0.7") + D(100 * good_years) / len(yearly) * D("0.3")
            text = f"média de {percent_text(roe)}; acima de 10% em {good_years} de {len(yearly)} anos"
        a.measure("ROE", text, points)

    _debt(a, f)

    if f.net_margin is None:
        a.missing("Margem líquida")
    else:
        curve = [("0", 0), ("0.10", 60), ("0.20", 100)]
        a.measure("Margem líquida", percent_text(f.net_margin), interpolate(f.net_margin, curve))

    if f.financial:
        a.not_applicable("Fluxo de caixa livre")
    elif f.free_cash_flow is None:
        a.missing("Fluxo de caixa livre")
    else:
        positive = f.free_cash_flow > 0
        a.measure("Fluxo de caixa livre", "positivo" if positive else "negativo", D(100 if positive else 0))

    if f.loss:
        a.measure("P/L", "empresa com prejuízo", D(0))
    elif f.pe is None:
        a.missing("P/L")
    else:
        points = interpolate(f.pe, [(p.pe_cheap, 100), (p.pe_expensive, 0)])
        text = number_text(f.pe)
        if f.historical_pe:
            relative = interpolate(f.pe / f.historical_pe, [("0.7", 100), ("1", 60), ("1.5", 0)])
            points = (points + relative) / 2
            text += f"; mediana dos últimos anos {number_text(f.historical_pe)}"
        a.measure("P/L", text, points)

    if f.pb is None:
        a.missing("P/VP")
    else:
        points = interpolate(f.pb, [(p.pb_cheap, 100), (p.pb_expensive, 0)]) if f.pb > 0 else D(0)
        a.measure("P/VP", number_text(f.pb), points)
    return a


def _lynch(f: Fundamentals) -> _Analysis:
    a = _Analysis()
    if f.loss:
        a.measure("PEG", "empresa com prejuízo", D(0))
    elif f.peg is not None and f.peg > 0:
        a.measure("PEG", number_text(f.peg), interpolate(f.peg, [("0.5", 100), ("1", 80), ("2", 40), ("3", 0)]))
    elif f.earnings_growth is not None and f.earnings_growth <= 0:
        a.measure("PEG", "lucro sem crescimento", D(0))
    else:
        a.missing("PEG")

    if f.earnings_growth is None:
        a.missing("Crescimento do lucro")
    else:
        # Explosive growth rarely lasts, so it does not get the top score.
        curve = [("-0.05", 0), ("0", 20), ("0.10", 70), ("0.20", 100), ("0.30", 100), ("0.60", 70)]
        points = interpolate(f.earnings_growth, curve)
        text = f"{percent_text(f.earnings_growth)} ao ano"
        if f.growth_years is not None:
            points = points * D("0.7") + f.growth_years * 100 * D("0.3")
            text += f"; subiu em {percent_text(f.growth_years)} dos anos"
        a.measure("Crescimento do lucro", text, points)

    _debt(a, f)
    return a


def _drawdown(price: Decimal | None, f: Fundamentals | None) -> tuple[_Analysis, Decimal | None]:
    a = _Analysis()
    drop = None
    if f is None or price is None or not f.high_52w:
        a.missing("Máxima de 52 semanas")
    else:
        drop = max(D(0), 1 - price / f.high_52w)
        curve = [("0", 0), ("0.10", 40), ("0.30", 100)]
        a.measure("Máxima de 52 semanas", f"{percent_text(drop)} abaixo", interpolate(drop, curve))
    if f is None or price is None or not f.avg_200d:
        a.missing("Média de 200 dias")
    else:
        distance = 1 - price / f.avg_200d
        side = "abaixo" if distance > 0 else "acima"
        curve = [("0", 0), ("0.05", 50), ("0.15", 100)]
        a.measure("Média de 200 dias", f"{percent_text(abs(distance))} {side}", interpolate(distance, curve))
    return a, drop


def score_candidate(c: Candidate, p: Parameters) -> Score:
    has_fundamentals = c.kind == "stock"
    has_quote = c.kind != "fixed_income" and c.price is not None
    f = c.fundamentals or Fundamentals()
    components: list[Component] = []
    highlights: list[str] = []
    incompleto = False
    opportunity = True

    if has_fundamentals:
        buffett, lynch = _buffett(f, p), _lynch(f)
        incompleto = buffett.incompleto or lynch.incompleto
        components += [
            Component("buffett", "Qualidade e preço (Buffett)", p.weight_buffett, buffett.points, buffett.details),
            Component("lynch", "Crescimento (Lynch)", p.weight_lynch, lynch.points, lynch.details),
        ]
        weights = p.weight_buffett + p.weight_lynch
        quality = (
            (buffett.points * p.weight_buffett + lynch.points * p.weight_lynch) / weights
            if weights
            else (buffett.points + lynch.points) / 2
        )
        opportunity = quality >= p.quality_floor
        if f.peg is not None and f.peg > 0 and not f.loss:
            highlights.append(f"PEG {number_text(f.peg)}")
        if f.roe is not None:
            highlights.append(f"ROE {percent_text(f.roe)}")

    if has_quote:
        analysis, drop = _drawdown(c.price, c.fundamentals)
        incompleto = incompleto or analysis.incompleto
        falling = drop is not None and drop >= D("0.05")
        components.append(
            Component(
                "em_baixa", "Em baixa",
                p.weight_drawdown if has_fundamentals else p.no_fundamentals_drawdown,
                analysis.points if opportunity else D(0),
                analysis.details,
                None if opportunity else "Não pontua: a qualidade está abaixo do piso",
            )
        )
        if falling:
            text = f"{percent_text(drop)} abaixo da máxima de 52 semanas"
            highlights.append(text if opportunity else f"{text}, sem contar como oportunidade")

    shortfall = max(D(0), c.goal_value - c.current_value) / c.goal_value if c.goal_value > 0 else D(0)
    text = f"{percent_text(shortfall)} abaixo do alvo" if shortfall > 0 else "já chegou ao alvo"
    components.append(
        Component(
            "deficit", "Espaço até o alvo",
            p.weight_deficit if has_fundamentals else p.no_fundamentals_deficit,
            shortfall * 100, [Detail("Posição", text, shortfall * 100)],
        )
    )
    if not c.current_value:
        highlights.append("nova posição")
    elif shortfall >= D("0.01"):
        highlights.append(f"posição {text}")

    rating = NEUTRAL_RATING if c.rating is None else c.rating
    rating_text = "sem nota, conta como 5" if c.rating is None else number_text(c.rating)
    components.append(
        Component(
            "rating", "Minha nota",
            p.weight_rating if has_fundamentals else p.no_fundamentals_rating,
            rating * 10, [Detail("Nota", rating_text, rating * 10)],
        )
    )
    if c.rating is not None:
        highlights.append(f"nota {number_text(c.rating)}")

    weights = sum((k.weight for k in components), D(0))
    points = sum((k.weight * k.points for k in components), D(0)) / weights if weights else NEUTRAL
    return Score(points.quantize(D("0.01")), components, not has_fundamentals, incompleto, highlights)


def goals_by_rating(category_goal: Decimal, ratings: Sequence[Decimal | None]) -> list[Decimal]:
    """Splits the category goal among its assets in proportion to their ratings."""
    weights = [NEUTRAL_RATING if n is None else n for n in ratings]
    total_sum = sum(weights, D(0))
    return [category_goal * weight / total_sum if total_sum else D(0) for weight in weights]
