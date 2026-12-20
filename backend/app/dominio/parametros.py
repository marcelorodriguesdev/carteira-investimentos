"""Parâmetros do motor de aporte, editáveis em Ajustes."""

from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, model_validator

Peso = Annotated[Decimal, Field(ge=0, le=100, decimal_places=0)]
Faixa = Annotated[Decimal, Field(gt=0, le=1000, decimal_places=2)]


class Parametros(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    # Ações, que têm fundamentos
    peso_buffett: Peso = Decimal(35)
    peso_lynch: Peso = Decimal(25)
    peso_em_baixa: Peso = Decimal(15)
    peso_deficit: Peso = Decimal(10)
    peso_nota: Peso = Decimal(15)

    # ETFs, FIIs, cripto e renda fixa
    sem_fundamentos_em_baixa: Peso = Decimal(30)
    sem_fundamentos_deficit: Peso = Decimal(40)
    sem_fundamentos_nota: Peso = Decimal(30)

    # Abaixo deste piso, a queda de uma ação não conta como oportunidade.
    piso_qualidade: Peso = Decimal(60)
    concentracao_maxima: Annotated[Decimal, Field(ge=10, le=100, decimal_places=0)] = Decimal(40)
    minimo_por_ativo: Annotated[Decimal, Field(ge=0, le=100000, decimal_places=2)] = Decimal(10)
    cotas_inteiras_b3: bool = True

    pl_barato: Faixa = Decimal(10)
    pl_caro: Faixa = Decimal(30)
    pvp_barato: Faixa = Decimal(1)
    pvp_caro: Faixa = Decimal(5)

    @model_validator(mode="after")
    def conferir(self):
        if not (self.peso_buffett + self.peso_lynch + self.peso_em_baixa + self.peso_deficit + self.peso_nota):
            raise ValueError("Dê peso a pelo menos um critério das ações")
        # A renda fixa não usa "em baixa", então os outros dois não podem zerar juntos.
        if not (self.sem_fundamentos_deficit + self.sem_fundamentos_nota):
            raise ValueError("Sem fundamentos, dê peso ao espaço até o alvo ou à nota")
        if self.pl_barato >= self.pl_caro or self.pvp_barato >= self.pvp_caro:
            raise ValueError("O limite barato precisa ser menor que o caro")
        return self
