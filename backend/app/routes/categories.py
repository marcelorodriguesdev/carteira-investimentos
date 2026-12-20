from fastapi import APIRouter

from app.schemas.categories import AssetTargetIn, CategoryOut, TargetIn
from app.routes.common import Session
from app.services import categories

routes = APIRouter(prefix="/categories", tags=["categories"])


@routes.get("", response_model=list[CategoryOut])
def list_all(session: Session):
    return categories.list_all(session)


@routes.put("/targets", response_model=list[CategoryOut])
def save_targets(targets: list[TargetIn], session: Session):
    return categories.save_targets(session, [(m.category_id, m.target_percent) for m in targets])


@routes.put("/{category_id}/asset-targets", status_code=204)
def save_asset_targets(category_id: int, targets: list[AssetTargetIn], session: Session):
    categories.save_asset_targets(session, category_id, [(m.asset_id, m.target_percent) for m in targets])
