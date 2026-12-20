from fastapi import APIRouter

from app.domain.parameters import Parameters
from app.schemas.contributions import (
    NewContribution,
    ContributionOut,
    SettingsOut,
    ReviewIn,
    ReviewOut,
    SimulationIn,
    SimulationOut,
)
from app.routes.common import Provider, Session
from app.services import contributions, settings, quotes, fundamentals, simulation

routes = APIRouter(tags=["contributions"])


@routes.get("/contributions", response_model=list[ContributionOut])
def list_all(session: Session):
    return contributions.list_all(session)


@routes.post("/contributions/simulate", response_model=SimulationOut)
def simulate(data: SimulationIn, session: Session, provider: Provider):
    # If Yahoo fails, the simulation goes on with what is saved.
    quotes.refresh(session, provider, force=False)
    fundamentals.refresh(session, provider)
    return simulation.simulate(session, data.amount_brl)


@routes.post("/contributions/review", response_model=ReviewOut)
def review(data: ReviewIn, session: Session):
    return contributions.review(session, data)


@routes.post("/contributions", response_model=ContributionOut)
def confirm(data: NewContribution, session: Session):
    return contributions.describe(contributions.confirm(session, data), can_undo=True)


@routes.post("/contributions/{contribution_id}/undo", response_model=ContributionOut)
def undo(contribution_id: int, session: Session):
    return contributions.describe(contributions.undo(session, contribution_id), can_undo=False)


@routes.get("/settings/contribution", response_model=SettingsOut)
def show_settings(session: Session):
    return {"current": settings.get(session), "default": Parameters()}


@routes.put("/settings/contribution", response_model=SettingsOut)
def save_settings(data: Parameters, session: Session):
    settings.save(session, data)
    return {"current": data, "default": Parameters()}
