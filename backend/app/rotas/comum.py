from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.db import obter_sessao

Sessao = Annotated[Session, Depends(obter_sessao)]
