from decimal import Decimal

from app.dominio.fundamentos import Fundamentos
from app.mercado.base import TICKER_CAMBIO, DadosCotacao, MotivoFalha


class ProvedorFalso:
    """Fonte de preços para testes: sem rede, com falhas sob controle."""

    def __init__(self):
        self.dados: dict[str, DadosCotacao] = {}
        self.empresas: dict[str, Fundamentos] = {}
        self.fora_do_ar = False
        self.pedidos: list[list[str]] = []

    def definir(self, ticker: str, preco: str, moeda: str = "USD", anterior: str | None = None) -> None:
        self.dados[ticker] = DadosCotacao(
            ticker, Decimal(preco), moeda, Decimal(anterior) if anterior else None, nome=f"Nome {ticker}"
        )

    def definir_cambio(self, valor: str) -> None:
        self.definir(TICKER_CAMBIO, valor, "BRL")

    def cotacoes(self, tickers: list[str]) -> dict[str, DadosCotacao | MotivoFalha]:
        self.pedidos.append(list(tickers))
        if self.fora_do_ar:
            return dict.fromkeys(tickers, MotivoFalha.INDISPONIVEL)
        return {t: self.dados.get(t, MotivoFalha.NAO_ENCONTRADO) for t in tickers}

    def fundamentos(self, tickers: list[str]) -> dict[str, Fundamentos | MotivoFalha]:
        if self.fora_do_ar:
            return dict.fromkeys(tickers, MotivoFalha.INDISPONIVEL)
        return {t: self.empresas.get(t, MotivoFalha.NAO_ENCONTRADO) for t in tickers}
