from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.db import obter_sessao
from app.mercado import obter_provedor
from app.mercado.base import MarketDataProvider

Sessao = Annotated[Session, Depends(obter_sessao)]
Provedor = Annotated[MarketDataProvider, Depends(obter_provedor)]
