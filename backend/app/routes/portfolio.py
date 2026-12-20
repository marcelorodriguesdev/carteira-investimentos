from datetime import UTC, datetime

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.errors import not_found
from app.schemas.portfolio import RefreshOut, PortfolioOut, TickerOut
from app.schemas.overview import OverviewOut
from app.models import Category
from app.routes.common import Provider, Session
from app.services import backup, portfolio, quotes, overview
from app.services.assets import normalize_ticker

routes = APIRouter(tags=["portfolio"])


@routes.get("/portfolio", response_model=PortfolioOut)
def show(session: Session):
    return portfolio.build(session)


@routes.get("/overview", response_model=OverviewOut)
def show_overview(session: Session):
    return overview.build(session)


@routes.post("/quotes/refresh", response_model=RefreshOut)
def refresh(session: Session, provider: Provider, force: bool = False):
    return quotes.refresh(session, provider, force)


@routes.get("/market/ticker", response_model=TickerOut)
def lookup_ticker(ticker: str, category_id: int, session: Session, provider: Provider):
    category = session.get(Category, category_id)
    if category is None:
        raise not_found("Categoria")
    data = quotes.lookup(
        session, provider, normalize_ticker(ticker, category.slug), category.base_currency
    )
    session.commit()
    return data


@routes.get("/backup", include_in_schema=False)
def download_backup(session: Session):
    """Same content as the script, to save from the browser."""
    name = f"carteira-{datetime.now(UTC):%Y%m%d-%H%M%S}.json"
    return JSONResponse(
        backup.export(session.get_bind()),
        headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "no-store"},
    )
