from collections import Counter

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.errors import DomainError, not_found
from app.schemas.tags import TagColor
from app.models import Asset, Tag, asset_tags


def list_with_usage(session: Session) -> list[dict]:
    usage = dict(
        session.execute(
            select(asset_tags.c.tag_id, func.count())
            .join(Asset, Asset.id == asset_tags.c.asset_id)
            .where(Asset.archived_at.is_(None))
            .group_by(asset_tags.c.tag_id)
        ).all()
    )
    tags = sorted(session.scalars(select(Tag)), key=lambda t: t.name.casefold())
    return [{"id": t.id, "name": t.name, "color": t.color, "asset_count": usage.get(t.id, 0)} for t in tags]


def _require_free_name(session: Session, name: str, ignore: int | None = None) -> list[Tag]:
    # casefold in Python: SQLite's lower() does not handle accents.
    tags = list(session.scalars(select(Tag)))
    if any(t.name.casefold() == name.casefold() and t.id != ignore for t in tags):
        raise DomainError(f"Já existe uma tag chamada {name}", 409)
    return tags


def create(session: Session, name: str, color: TagColor | None) -> Tag:
    tags = _require_free_name(session, name)
    if color is None:
        usages = Counter(t.color for t in tags)
        color = min(TagColor, key=lambda c: usages[c.value])
    tag = Tag(name=name, color=color.value)
    session.add(tag)
    session.commit()
    return tag


def update(session: Session, tag_id: int, name: str, color: TagColor) -> Tag:
    tag = session.get(Tag, tag_id)
    if tag is None:
        raise not_found("Tag")
    _require_free_name(session, name, ignore=tag_id)
    tag.name, tag.color = name, color.value
    session.commit()
    return tag


def remove(session: Session, tag_id: int) -> None:
    tag = session.get(Tag, tag_id)
    if tag is None:
        raise not_found("Tag")
    session.delete(tag)
    session.commit()
