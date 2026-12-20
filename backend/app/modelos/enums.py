from enum import StrEnum

from sqlalchemy import Enum


class Moeda(StrEnum):
    BRL = "BRL"
    USD = "USD"


class ModoPreco(StrEnum):
    MERCADO = "mercado"
    MANUAL = "manual"


class Subtipo(StrEnum):
    ACAO = "acao"
    ETF = "etf"
    FII = "fii"
    CRIPTO = "cripto"
    RENDA_FIXA = "renda_fixa"


class OrigemValor(StrEnum):
    CADASTRO = "cadastro"
    RENDIMENTO = "rendimento"
    APORTE = "aporte"
    RESGATE = "resgate"


class StatusAporte(StrEnum):
    CONFIRMADO = "confirmado"
    DESFEITO = "desfeito"


class TipoFluxo(StrEnum):
    APORTE = "aporte"
    CADASTRO = "cadastro"
    AJUSTE = "ajuste"
    RESGATE = "resgate"
    REMOCAO = "remocao"


def coluna_enum(enum: type[StrEnum], nome: str) -> Enum:
    """Texto com CHECK, igual nos dois bancos e fácil de migrar."""
    return Enum(
        enum, name=nome, native_enum=False, create_constraint=True, length=20,
        values_callable=lambda e: [m.value for m in e],
    )
