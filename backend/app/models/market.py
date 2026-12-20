from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models.enums import Currency, coluna_enum
from app.types import UTCDateTime, now, price_type


class Quote(Base):
    """Price cache. The USD/BRL rate lives here as the BRL=X ticker."""

    __tablename__ = "quotes"

    ticker: Mapped[str] = mapped_column(String(30), primary_key=True)
    price: Mapped[Decimal] = mapped_column(price_type())
    currency: Mapped[Currency] = mapped_column(coluna_enum(Currency, "currency"))
    previous_close: Mapped[Decimal | None] = mapped_column(price_type())
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now)


class Fundamental(Base):
    __tablename__ = "fundamentals"

    ticker: Mapped[str] = mapped_column(String(30), primary_key=True)
    metrics: Mapped[dict[str, Any]] = mapped_column(JSON)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now)
