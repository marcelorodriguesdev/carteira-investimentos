from fastapi import APIRouter

from app.schemas.assets import AssetUpdate, NewAsset, AssetOut, RemovalOut, NewValue, ValueOut
from app.routes.common import Provider, Session
from app.services import assets

routes = APIRouter(prefix="/assets", tags=["assets"])


@routes.get("", response_model=list[AssetOut])
def list_all(session: Session):
    return assets.list_all(session)


@routes.post("", response_model=AssetOut, status_code=201)
def create(data: NewAsset, session: Session, provider: Provider):
    return assets.create(session, provider, data)


@routes.put("/{asset_id}", response_model=AssetOut)
def update(asset_id: int, data: AssetUpdate, session: Session, provider: Provider):
    return assets.update(session, provider, asset_id, data)


@routes.delete("/{asset_id}", response_model=RemovalOut)
def remove(asset_id: int, session: Session):
    return {"result": assets.remove(session, asset_id)}


@routes.get("/{asset_id}/values", response_model=list[ValueOut])
def list_values(asset_id: int, session: Session):
    return assets.list_values(session, asset_id)


@routes.post("/{asset_id}/values", response_model=AssetOut, status_code=201)
def update_value(asset_id: int, data: NewValue, session: Session):
    return assets.update_value(session, asset_id, data.value, data.is_flow)


@routes.delete("/{asset_id}/values/{value_id}", response_model=AssetOut)
def undo_value(asset_id: int, value_id: int, session: Session):
    return assets.undo_value(session, asset_id, value_id)
