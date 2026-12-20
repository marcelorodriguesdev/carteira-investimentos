from datetime import datetime
from decimal import Decimal

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.models.portfolio import Asset
from app.models.enums import ContributionStatus, CashFlowType, coluna_enum
from app.types import UTCDateTime, ExactDecimal, now, fx_rate_type, money_type, price_type, quantity_type


class Contribution(Base):
    __tablename__ = "contributions"

    id: Mapped[int] = mapped_column(primary_key=True)
    idempotency_key: Mapped[str] = mapped_column(String(64), unique=True)
    content_hash: Mapped[str] = mapped_column(String(64))
    data: Mapped[datetime] = mapped_column(UTCDateTime(), default=now, index=True)
    total_brl: Mapped[Decimal] = mapped_column(money_type())
    fx_rate_used: Mapped[Decimal] = mapped_column(fx_rate_type())
    status: Mapped[ContributionStatus] = mapped_column(
        coluna_enum(ContributionStatus, "status"), default=ContributionStatus.CONFIRMED
    )

    items: Mapped[list["ContributionItem"]] = relationship(back_populates="contribution", cascade="all, delete-orphan")


class ContributionItem(Base):
    __tablename__ = "contribution_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    contribution_id: Mapped[int] = mapped_column(ForeignKey("contributions.id", ondelete="CASCADE"), index=True)
    asset_id: Mapped[int] = mapped_column(ForeignKey("assets.id"), index=True)
    amount_brl: Mapped[Decimal] = mapped_column(money_type())
    native_amount: Mapped[Decimal] = mapped_column(money_type())
    price_used: Mapped[Decimal | None] = mapped_column(price_type())
    quantity: Mapped[Decimal | None] = mapped_column(quantity_type())
    score: Mapped[Decimal | None] = mapped_column(ExactDecimal(5, 2))
    reason: Mapped[str] = mapped_column(Text, default="")

    contribution: Mapped[Contribution] = relationship(back_populates="items")
    asset: Mapped[Asset] = relationship()


class CashFlow(Base):
    """Money that came in or went out. Subtracted from the change to isolate the gain."""

    __tablename__ = "cash_flows"

    id: Mapped[int] = mapped_column(primary_key=True)
    data: Mapped[datetime] = mapped_column(UTCDateTime(), default=now, index=True)
    asset_id: Mapped[int] = mapped_column(ForeignKey("assets.id", ondelete="CASCADE"), index=True)
    contribution_id: Mapped[int | None] = mapped_column(ForeignKey("contributions.id", ondelete="CASCADE"), index=True)
    kind: Mapped[CashFlowType] = mapped_column(coluna_enum(CashFlowType, "kind"))
    amount_brl: Mapped[Decimal] = mapped_column(money_type())
    amount_usd: Mapped[Decimal] = mapped_column(money_type())
