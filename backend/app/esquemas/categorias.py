from decimal import Decimal
from typing import Annotated

from pydantic import Field

from app.esquemas.comum import DecimalTexto, Entrada, Saida
from app.modelos.enums import Moeda


class CategoriaSaida(Saida):
    id: int
    slug: str
    nome: str
    meta_percentual: Decimal
    moeda_base: Moeda
    cor: str
    ordem: int


class MetaEntrada(Entrada):
    categoria_id: int
    meta_percentual: Annotated[DecimalTexto, Field(ge=0, le=100, decimal_places=2)]
