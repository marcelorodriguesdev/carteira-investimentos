from dataclasses import asdict, dataclass, fields
from decimal import Decimal


@dataclass(frozen=True)
class Fundamentals:
    """A company's metrics. Ratios as fractions (0.22 = 22%); None = the source did not report it."""

    financial: bool = False  # banks and insurers: debt and free cash flow are not comparable
    loss: bool = False
    roe: Decimal | None = None
    yearly_roe: tuple[Decimal, ...] = ()
    debt_to_equity: Decimal | None = None
    net_margin: Decimal | None = None
    free_cash_flow: Decimal | None = None
    pe: Decimal | None = None
    historical_pe: Decimal | None = None
    pb: Decimal | None = None
    peg: Decimal | None = None
    earnings_growth: Decimal | None = None
    growth_years: Decimal | None = None  # share of the years in which earnings rose
    high_52w: Decimal | None = None
    avg_200d: Decimal | None = None

    def to_json(self) -> dict:
        def text(value):
            if isinstance(value, tuple):
                return [str(v) for v in value]
            return str(value) if isinstance(value, Decimal) else value

        return {key: text(value) for key, value in asdict(self).items()}

    @classmethod
    def from_json(cls, data: dict) -> "Fundamentals":
        def value(v):
            if isinstance(v, list):
                return tuple(Decimal(i) for i in v)
            return Decimal(v) if isinstance(v, str) else v

        known = {f.name for f in fields(cls)}
        return cls(**{k: value(v) for k, v in data.items() if k in known})
