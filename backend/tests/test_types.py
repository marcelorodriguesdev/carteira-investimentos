from datetime import UTC, datetime, timedelta, timezone
from decimal import Decimal

import pytest
from sqlalchemy import text
from sqlalchemy.dialects import postgresql, sqlite

from app.models import Quote
from app.models.enums import Currency
from app.types import UTCDateTime, ExactDecimal, money_type


@pytest.mark.parametrize("value", ["0.1", "12345678901234.1234567891", "-0.0000000001", "0"])
def test_decimal_round_trip_is_lossless(session, value):
    session.add(Quote(ticker="X", price=Decimal(value), currency=Currency.USD))
    session.commit()
    session.expire_all()
    assert session.get(Quote, "X").price == Decimal(value)
    assert session.scalar(text("SELECT typeof(price) FROM quotes")) == "text"


@pytest.mark.parametrize("dialect", [sqlite.dialect(), postgresql.dialect()])
def test_rounds_half_cent_up(dialect):
    assert Decimal(money_type().process_bind_param(Decimal("1.005"), dialect)) == Decimal("1.01")


@pytest.mark.parametrize("value", [0.1, True, "1"])
def test_rejects_non_decimal(value):
    with pytest.raises(TypeError):
        money_type().process_bind_param(value, sqlite.dialect())


@pytest.mark.parametrize("value", ["NaN", "Infinity", "1000"])
def test_rejects_invalid_or_too_large_value(value):
    with pytest.raises(ValueError):
        ExactDecimal(5, 2).process_bind_param(Decimal(value), sqlite.dialect())


def test_datetime_in_utc():
    kind, dialect = UTCDateTime(), sqlite.dialect()
    brasilia = datetime(2026, 1, 1, 22, tzinfo=timezone(timedelta(hours=-3)))
    assert kind.process_bind_param(brasilia, dialect) == datetime(2026, 1, 2, 1, tzinfo=UTC)
    assert kind.process_result_value(datetime(2026, 1, 2, 1), dialect) == brasilia
    with pytest.raises(ValueError):
        kind.process_bind_param(datetime(2026, 1, 1), dialect)
