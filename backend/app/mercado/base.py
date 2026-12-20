from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from typing import Protocol

from app.dominio.fundamentos import Fundamentos

TICKER_CAMBIO = "BRL=X"  # reais por dólar


class MotivoFalha(StrEnum):
    NAO_ENCONTRADO = "nao_encontrado"
    INDISPONIVEL = "indisponivel"


@dataclass(frozen=True)
class DadosCotacao:
    ticker: str
    preco: Decimal
    moeda: str
    fechamento_anterior: Decimal | None = None
    nome: str | None = None
    tipo: str | None = None


class MarketDataProvider(Protocol):
    """Fonte de preços. Para trocar o Yahoo, basta outra classe com estes métodos."""

    def cotacoes(self, tickers: list[str]) -> dict[str, DadosCotacao | MotivoFalha]:
        """Devolve um resultado para cada ticker pedido e nunca levanta exceção."""
        ...

    def fundamentos(self, tickers: list[str]) -> dict[str, Fundamentos | MotivoFalha]:
        """Mesmo contrato. Em ETFs e cripto, traz só as referências de preço."""
        ...
