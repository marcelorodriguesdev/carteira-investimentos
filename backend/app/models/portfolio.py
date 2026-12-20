from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, Column, ForeignKey, String, Table
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.models.enums import PricingMode, Currency, ValueSource, Subtype, coluna_enum
from app.types import UTCDateTime, ExactDecimal, now, money_type, percent_type, price_type, quantity_type

asset_tags = Table(
    "asset_tags",
    Base.metadata,
    Column("asset_id", ForeignKey("assets.id", ondelete="CASCADE"), primary_key=True),
    Column("tag_id", ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True, index=True),
)


class Category(Base):
    __tablename__ = "categories"
    # CAST: SQLite stores decimals as text, and text does not compare with numbers.
    __table_args__ = (CheckConstraint("CAST(target_percent AS NUMERIC) BETWEEN 0 AND 100", name="target"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(80))
    target_percent: Mapped[Decimal] = mapped_column(percent_type())
    base_currency: Mapped[Currency] = mapped_column(coluna_enum(Currency, "base_currency"))
    color: Mapped[str] = mapped_column(String(20))
    position: Mapped[int]

    assets: Mapped[list["Asset"]] = relationship(back_populates="category")


class Asset(Base):
    __tablename__ = "assets"
    __table_args__ = (
        CheckConstraint("rating IS NULL OR CAST(rating AS NUMERIC) BETWEEN 0 AND 10", name="rating"),
        CheckConstraint("CAST(quantity AS NUMERIC) >= 0", name="quantity"),
        CheckConstraint("pricing_mode = 'manual' OR ticker IS NOT NULL", name="market_ticker"),
        CheckConstraint("pricing_mode = 'market' OR manual_value IS NOT NULL", name="manual_value"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    ticker: Mapped[str | None] = mapped_column(String(30), index=True)
    subtype: Mapped[Subtype] = mapped_column(coluna_enum(Subtype, "subtype"))
    pricing_mode: Mapped[PricingMode] = mapped_column(coluna_enum(PricingMode, "pricing_mode"))
    quantity: Mapped[Decimal] = mapped_column(quantity_type(), default=Decimal(0))
    manual_value: Mapped[Decimal | None] = mapped_column(money_type())
    manual_price: Mapped[Decimal | None] = mapped_column(price_type())
    currency: Mapped[Currency] = mapped_column(coluna_enum(Currency, "currency"))
    rating: Mapped[Decimal | None] = mapped_column(ExactDecimal(4, 2))
    # Share of the category, in percent (0 to 100, checked by the API). Set on all assets of a category or on none.
    category_target: Mapped[Decimal | None] = mapped_column(percent_type())
    on_watchlist: Mapped[bool] = mapped_column(default=False)
    invested_amount: Mapped[Decimal | None] = mapped_column(money_type())
    applied_at: Mapped[date | None] = mapped_column(Date)  # when the money was applied, if the owner says
    maturity: Mapped[str | None] = mapped_column(String(60))
    rate_index: Mapped[str | None] = mapped_column(String(60))
    archived_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now, onupdate=now)

    category: Mapped[Category] = relationship(back_populates="assets")
    tags: Mapped[list["Tag"]] = relationship(secondary=asset_tags, back_populates="assets")
    manual_values: Mapped[list["ManualValue"]] = relationship(
        back_populates="asset", cascade="all, delete-orphan", order_by="ManualValue.data"
    )


class Tag(Base):
    __tablename__ = "tags"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(40), unique=True)
    color: Mapped[str] = mapped_column(String(20))

    assets: Mapped[list[Asset]] = relationship(secondary=asset_tags, back_populates="tags")


class ManualValue(Base):
    __tablename__ = "manual_values"

    id: Mapped[int] = mapped_column(primary_key=True)
    asset_id: Mapped[int] = mapped_column(ForeignKey("assets.id", ondelete="CASCADE"), index=True)
    data: Mapped[datetime] = mapped_column(UTCDateTime(), default=now)
    value: Mapped[Decimal] = mapped_column(money_type())
    source: Mapped[ValueSource] = mapped_column(coluna_enum(ValueSource, "source"))

    asset: Mapped[Asset] = relationship(back_populates="manual_values")
