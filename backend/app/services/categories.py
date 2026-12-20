from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.errors import DomainError
from app.models import Asset, Category


def list_all(session: Session) -> list[Category]:
    return list(session.scalars(select(Category).order_by(Category.position)))


def save_targets(session: Session, targets: list[tuple[int, Decimal]]) -> list[Category]:
    """Saves all targets at once: only then is the 100% total guaranteed."""
    categories = list_all(session)
    updated = dict(targets)
    if len(targets) != len(updated) or updated.keys() != {c.id for c in categories}:
        raise DomainError("Informe a meta de cada categoria exatamente uma vez")
    if sum(updated.values()) != 100:
        raise DomainError("As metas precisam somar 100%")
    for category in categories:
        category.target_percent = updated[category.id]
    session.commit()
    return categories


def save_asset_targets(session: Session, category_id: int, targets: list[tuple[int, Decimal]]) -> None:
    """Splits a category among its assets. An empty list goes back to splitting by rating."""
    if session.get(Category, category_id) is None:
        raise DomainError("Categoria não encontrada")
    asset_list = list(
        session.scalars(select(Asset).where(Asset.category_id == category_id, Asset.archived_at.is_(None)))
    )
    updated = dict(targets)
    if targets:
        if len(targets) != len(updated) or updated.keys() != {a.id for a in asset_list}:
            raise DomainError("Informe a meta de cada ativo da categoria exatamente uma vez")
        if sum(updated.values()) != 100:
            raise DomainError("As metas dos ativos precisam somar 100%")
    for asset in asset_list:
        asset.category_target = updated.get(asset.id)
    session.commit()
