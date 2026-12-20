"""Column types that keep the exact value on SQLite and Postgres."""

from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal, localcontext

from sqlalchemy import DateTime, Numeric, String
from sqlalchemy.types import TypeDecorator


class ExactDecimal(TypeDecorator):
    """NUMERIC on Postgres and text on SQLite, which would turn NUMERIC into float."""

    impl = Numeric
    cache_ok = True

    def __init__(self, precision: int, scale: int):
        super().__init__(precision, scale)
        self.precision = precision
        self.scale = scale

    def load_dialect_impl(self, dialect):
        if dialect.name == "sqlite":
            return dialect.type_descriptor(String(self.precision + 2))
        return dialect.type_descriptor(Numeric(self.precision, self.scale))

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if isinstance(value, bool) or not isinstance(value, (Decimal, int)):
            raise TypeError(f"Use Decimal, não {type(value).__name__}")
        value = Decimal(value)
        if not value.is_finite():
            raise ValueError("O valor precisa ser finito")
        if value and value.adjusted() >= self.precision - self.scale:
            raise ValueError("Valor grande demais para a coluna")
        with localcontext() as context:
            context.prec = self.precision + 2
            value = value.quantize(Decimal(1).scaleb(-self.scale), rounding=ROUND_HALF_UP)
        return format(value, "f") if dialect.name == "sqlite" else value

    def process_result_value(self, value, dialect):
        return None if value is None else Decimal(value)


class UTCDateTime(TypeDecorator):
    """SQLite drops the timezone; always store UTC and return it with a timezone."""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("Informe data e hora com fuso")
        return value.astimezone(UTC)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def now() -> datetime:
    return datetime.now(UTC)


def money_type() -> ExactDecimal:
    return ExactDecimal(20, 2)


def price_type() -> ExactDecimal:
    return ExactDecimal(24, 10)


def quantity_type() -> ExactDecimal:
    return ExactDecimal(30, 12)


def fx_rate_type() -> ExactDecimal:
    return ExactDecimal(16, 8)


def percent_type() -> ExactDecimal:
    return ExactDecimal(5, 2)
