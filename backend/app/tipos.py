"""Tipos de coluna que preservam o valor exato em SQLite e Postgres."""

from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal, localcontext

from sqlalchemy import DateTime, Numeric, String
from sqlalchemy.types import TypeDecorator


class DecimalExato(TypeDecorator):
    """NUMERIC no Postgres e texto no SQLite, que converteria NUMERIC em float."""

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
        valor = Decimal(value)
        if not valor.is_finite():
            raise ValueError("O valor precisa ser finito")
        if valor and valor.adjusted() >= self.precision - self.scale:
            raise ValueError("Valor grande demais para a coluna")
        with localcontext() as contexto:
            contexto.prec = self.precision + 2
            valor = valor.quantize(Decimal(1).scaleb(-self.scale), rounding=ROUND_HALF_UP)
        return format(valor, "f") if dialect.name == "sqlite" else valor

    def process_result_value(self, value, dialect):
        return None if value is None else Decimal(value)


class DataHoraUTC(TypeDecorator):
    """O SQLite descarta o fuso; grava sempre em UTC e devolve com fuso."""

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


def agora() -> datetime:
    return datetime.now(UTC)


def tipo_dinheiro() -> DecimalExato:
    return DecimalExato(20, 2)


def tipo_preco() -> DecimalExato:
    return DecimalExato(24, 10)


def tipo_quantidade() -> DecimalExato:
    return DecimalExato(30, 12)


def tipo_cambio() -> DecimalExato:
    return DecimalExato(16, 8)


def tipo_percentual() -> DecimalExato:
    return DecimalExato(5, 2)
