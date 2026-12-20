from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.modelos.enums import Moeda


class CategoriaSaida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    nome: str
    meta_percentual: Decimal
    moeda_base: Moeda
    cor: str
    ordem: int
