from fastapi import APIRouter

from app.schemas.tags import TagWithUsage, TagUpdate, NewTag, TagOut
from app.routes.common import Session
from app.services import tags

routes = APIRouter(prefix="/tags", tags=["tags"])


@routes.get("", response_model=list[TagWithUsage])
def list_all(session: Session):
    return tags.list_with_usage(session)


@routes.post("", response_model=TagOut, status_code=201)
def create(data: NewTag, session: Session):
    return tags.create(session, data.name, data.color)


@routes.put("/{tag_id}", response_model=TagOut)
def update(tag_id: int, data: TagUpdate, session: Session):
    return tags.update(session, tag_id, data.name, data.color)


@routes.delete("/{tag_id}", status_code=204)
def remove(tag_id: int, session: Session):
    tags.remove(session, tag_id)
