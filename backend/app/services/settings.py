from sqlalchemy.orm import Session

from app.domain.parameters import Parameters
from app.models import EngineSettings

KEY = "contribution"


def get(session: Session) -> Parameters:
    saved = session.get(EngineSettings, KEY)
    return Parameters.model_validate(saved.value) if saved else Parameters()


def save(session: Session, parameters: Parameters) -> None:
    session.merge(EngineSettings(key=KEY, value=parameters.model_dump(mode="json")))
    session.commit()
