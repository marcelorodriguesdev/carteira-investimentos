from decimal import Decimal

import pytest
from sqlalchemy import func, inspect, select
from sqlalchemy.exc import IntegrityError

from alembic import command
from app.db import Base
from app.models import Asset, Category, Tag, ManualValue
from app.models.enums import PricingMode, Currency, Subtype
from scripts.seed import seed_categories, seed_examples


def test_migration_creates_all_tables_and_reverts(engine, alembic_cfg):
    assert set(Base.metadata.tables) <= set(inspect(engine).get_table_names())
    command.check(alembic_cfg)  # fails if the models drift from the migrations
    command.downgrade(alembic_cfg, "base")
    assert set(inspect(engine).get_table_names()) == {"alembic_version"}


def test_seed_does_not_duplicate(session):
    for _ in range(2):
        seed_categories(session)
        seed_examples(session)
        session.commit()
    count = [session.scalar(select(func.count()).select_from(m)) for m in (Category, Asset, Tag, ManualValue)]
    assert count == [4, 6, 2, 1]
    assert sum(c.target_percent for c in session.scalars(select(Category))) == Decimal(100)


def test_seed_keeps_edited_targets(session):
    seed_categories(session)
    stocks = session.scalar(select(Category).where(Category.slug == "stocks"))
    stocks.target_percent = Decimal(40)
    session.commit()
    seed_categories(session)
    session.commit()
    session.expire_all()
    assert stocks.target_percent == Decimal(40)


@pytest.mark.parametrize(
    "change",
    [
        {"rating": Decimal("10.5")},
        {"rating": Decimal(-1)},
        {"quantity": Decimal(-1)},
        {"ticker": None},
        {"pricing_mode": PricingMode.MANUAL},
        {"category_id": 999},
    ],
)
def test_database_rejects_invalid_asset(session, change):
    seed_categories(session)
    valid = dict(
        category_id=1, name="A", ticker="A", subtype=Subtype.STOCK,
        pricing_mode=PricingMode.MARKET, currency=Currency.USD, rating=Decimal(10),
    )
    session.add(Asset(**valid))
    session.commit()
    session.add(Asset(**valid | change))
    with pytest.raises(IntegrityError):
        session.commit()
