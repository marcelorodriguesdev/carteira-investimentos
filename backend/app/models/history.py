import datetime as dt
from decimal import Decimal
from typing import Any

from sqlalchemy import JSON, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.types import UTCDateTime, fx_rate_type, money_type


class Snapshot(Base):
    __tablename__ = "snapshots"

    id: Mapped[int] = mapped_column(primary_key=True)
    data: Mapped[dt.date] = mapped_column(unique=True)
    total_brl: Mapped[Decimal] = mapped_column(money_type())
    total_usd: Mapped[Decimal] = mapped_column(money_type())
    fx_rate: Mapped[Decimal] = mapped_column(fx_rate_type())
    incompleto: Mapped[bool] = mapped_column(default=False)
    # Separates the cash flows already in the total from the later ones on the same day.
    updated_at: Mapped[dt.datetime] = mapped_column(UTCDateTime())

    categories: Mapped[list["SnapshotCategory"]] = relationship(
        back_populates="snapshot", cascade="all, delete-orphan"
    )


class SnapshotCategory(Base):
    __tablename__ = "snapshot_categories"

    snapshot_id: Mapped[int] = mapped_column(
        ForeignKey("snapshots.id", ondelete="CASCADE"), primary_key=True
    )
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"), primary_key=True, index=True)
    total_brl: Mapped[Decimal] = mapped_column(money_type())
    total_usd: Mapped[Decimal] = mapped_column(money_type())

    snapshot: Mapped[Snapshot] = relationship(back_populates="categories")


class EngineSettings(Base):
    __tablename__ = "settings"

    key: Mapped[str] = mapped_column(String(60), primary_key=True)
    value: Mapped[Any] = mapped_column(JSON)
