from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.errors import DomainError
from app.models import Category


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
