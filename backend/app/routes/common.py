from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.db import get_session
from app.market import get_provider
from app.market.base import MarketDataProvider

Session = Annotated[Session, Depends(get_session)]
Provider = Annotated[MarketDataProvider, Depends(get_provider)]
