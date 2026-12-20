from decimal import Decimal
from typing import Annotated, Any

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints


def _recusar_float(valor: Any) -> Any:
    if isinstance(valor, (float, bool)):
        raise ValueError("Envie números decimais como texto")
    return valor


DecimalTexto = Annotated[Decimal, BeforeValidator(_recusar_float)]
# Os tetos garantem que quantidade × preço × câmbio caiba nas colunas de dinheiro.
Dinheiro = Annotated[DecimalTexto, Field(ge=0, le=10**12, max_digits=20, decimal_places=2)]
Quantidade = Annotated[DecimalTexto, Field(ge=0, le=10**10, max_digits=30, decimal_places=12)]

Preco = Annotated[DecimalTexto, Field(gt=0, le=10**7, max_digits=24, decimal_places=10)]


def texto(maximo: int):
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=maximo)]


class Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Saida(BaseModel):
    model_config = ConfigDict(from_attributes=True)
