"""Registers the fixed categories and, with --examples, a few fictitious assets.

Can run many times: it never duplicates or overwrites what already exists.
"""

import argparse
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import session_factory
from app.models import Asset, Category, Tag, ManualValue
from app.models.enums import PricingMode, Currency, ValueSource, Subtype

CATEGORIES = [
    ("stocks", "Stocks", "35", Currency.USD, "blue"),
    ("br-fixed-income", "Renda Fixa BR", "60", Currency.BRL, "orange"),
    ("crypto", "Cripto", "5", Currency.USD, "purple"),
    ("br-stocks", "Ações Brasileiras", "0", Currency.BRL, "green"),
]

TAGS = {"Corretora Exemplo": "blue", "Banco Exemplo": "orange"}

# (category, name, ticker, subtype, quantity, rating, tag). Made-up positions.
MARKET_ASSETS = [
    ("stocks", "Vanguard S&P 500 ETF", "VOO", Subtype.ETF, "2", "9", "Corretora Exemplo"),
    ("stocks", "Apple", "AAPL", Subtype.STOCK, "0", "8", None),
    ("crypto", "Bitcoin", "BTC-USD", Subtype.CRYPTO, "0.01", "7", "Corretora Exemplo"),
    ("br-stocks", "Petrobras PN", "PETR4.SA", Subtype.STOCK, "10", "6", "Corretora Exemplo"),
    ("br-stocks", "CSHG Logística", "HGLG11.SA", Subtype.FII, "0", None, None),
]


def seed_categories(session: Session) -> None:
    # Only on an empty database: a stray category would break the 100% total.
    if session.scalar(select(func.count()).select_from(Category)):
        return
    for position, (slug, name, target, currency, color) in enumerate(CATEGORIES, start=1):
        session.add(
            Category(slug=slug, name=name, target_percent=Decimal(target), base_currency=currency, color=color, position=position)
        )
    session.flush()


def seed_examples(session: Session) -> bool:
    """Only on an empty portfolio, so examples never mix with real data."""
    if session.scalar(select(func.count()).select_from(Asset)):
        return False
    categories = {c.slug: c for c in session.scalars(select(Category))}
    tags = {t.name: t for t in session.scalars(select(Tag))}
    for name, color in TAGS.items():
        if name not in tags:
            tags[name] = Tag(name=name, color=color)

    for slug, name, ticker, subtype, qty, rating, tag in MARKET_ASSETS:
        category = categories[slug]
        session.add(
            Asset(
                category=category, name=name, ticker=ticker, subtype=subtype,
                pricing_mode=PricingMode.MARKET, quantity=Decimal(qty), currency=category.base_currency,
                rating=Decimal(rating) if rating else None, on_watchlist=Decimal(qty) == 0,
                tags=[tags[tag]] if tag else [],
            )
        )
    value = Decimal("5000.00")
    session.add(
        Asset(
            category=categories["br-fixed-income"], name="Tesouro Selic (exemplo)",
            subtype=Subtype.FIXED_INCOME, pricing_mode=PricingMode.MANUAL, manual_value=value,
            invested_amount=value, currency=Currency.BRL, rating=Decimal(8), rate_index="Selic", maturity="2031",
            tags=[tags["Banco Exemplo"]],
            manual_values=[ManualValue(value=value, source=ValueSource.REGISTRATION)],
        )
    )
    return True


def main() -> None:
    options = argparse.ArgumentParser(description=__doc__)
    options.add_argument("--examples", action="store_true")
    args = options.parse_args()
    with session_factory().begin() as session:
        seed_categories(session)
        if args.examples and not seed_examples(session):
            print("Já existem ativos cadastrados; exemplos não foram adicionados.")


if __name__ == "__main__":
    main()
