from enum import StrEnum

from sqlalchemy import Enum


class Currency(StrEnum):
    BRL = "BRL"
    USD = "USD"


class PricingMode(StrEnum):
    MARKET = "market"
    MANUAL = "manual"


class Subtype(StrEnum):
    STOCK = "stock"
    ETF = "etf"
    FII = "fii"
    CRYPTO = "crypto"
    FIXED_INCOME = "fixed_income"


class ValueSource(StrEnum):
    REGISTRATION = "registration"
    GAIN = "gain"
    CONTRIBUTION = "contribution"
    WITHDRAWAL = "withdrawal"


class ContributionStatus(StrEnum):
    CONFIRMED = "confirmed"
    UNDONE = "undone"


class CashFlowType(StrEnum):
    CONTRIBUTION = "contribution"
    REGISTRATION = "registration"
    ADJUSTMENT = "adjustment"
    WITHDRAWAL = "withdrawal"
    REMOVAL = "removal"


def coluna_enum(enum: type[StrEnum], name: str) -> Enum:
    """Text with a CHECK constraint, the same on both databases and easy to migrate."""
    return Enum(
        enum, name=name, native_enum=False, create_constraint=True, length=20,
        values_callable=lambda e: [m.value for m in e],
    )
