import logging
import math
import re
from concurrent.futures import ThreadPoolExecutor, wait
from decimal import Decimal

import yfinance as yf
from yfinance.exceptions import YFTickerMissingError

from app.mercado.base import DadosCotacao, MotivoFalha

log = logging.getLogger(__name__)
logging.getLogger("yfinance").setLevel(logging.CRITICAL)
# Sem isto, "ticker inexistente" e "sem internet" viram a mesma resposta vazia.
yf.config.debug.hide_exceptions = False

TICKER_VALIDO = re.compile(r"[A-Z0-9^][A-Z0-9.=^-]{0,23}")


def _decimal(valor, digitos: int | None = None) -> Decimal | None:
    """Converte pelo texto, para 670.7 não virar 670.70000000000004547."""
    if valor is None:
        return None
    numero = float(valor)
    if not math.isfinite(numero) or numero <= 0:
        return None
    return Decimal(f"{numero:.{digitos}g}" if digitos else repr(numero))


class ProvedorYahoo:
    def __init__(self, tempo_por_ticker: int = 8, tempo_total: int = 20, paralelos: int = 8):
        self.tempo_por_ticker = tempo_por_ticker
        self.tempo_total = tempo_total
        self.paralelos = paralelos

    def cotacoes(self, tickers: list[str]) -> dict[str, DadosCotacao | MotivoFalha]:
        if not tickers:
            return {}
        # Um pedido por ticker, em paralelo: é o que traz moeda e nome junto com o preço.
        executor = ThreadPoolExecutor(self.paralelos)
        tarefas = {executor.submit(self._buscar, t): t for t in dict.fromkeys(tickers)}
        prontas, _ = wait(tarefas, timeout=self.tempo_total)
        executor.shutdown(wait=False, cancel_futures=True)
        return {
            ticker: tarefa.result() if tarefa in prontas else MotivoFalha.INDISPONIVEL
            for tarefa, ticker in tarefas.items()
        }

    def _buscar(self, ticker: str) -> DadosCotacao | MotivoFalha:
        if not TICKER_VALIDO.fullmatch(ticker):
            return MotivoFalha.NAO_ENCONTRADO
        try:
            fonte = yf.Ticker(ticker)
            historico = fonte.history(period="5d", auto_adjust=False, timeout=self.tempo_por_ticker)
            dados = fonte.history_metadata
            fechamentos = historico["Close"].dropna()
            preco = _decimal(dados.get("regularMarketPrice"))
            if preco is None and len(fechamentos):
                preco = _decimal(fechamentos.iloc[-1], 7)
            moeda = dados.get("currency")
            if preco is None or not moeda:
                return MotivoFalha.NAO_ENCONTRADO
            return DadosCotacao(
                ticker=ticker,
                preco=preco,
                moeda=moeda,
                # A última linha é o pregão atual; a anterior, o fechamento de referência.
                # O Yahoo manda float32, com 7 dígitos confiáveis.
                fechamento_anterior=_decimal(fechamentos.iloc[-2], 7) if len(fechamentos) > 1 else None,
                nome=dados.get("longName") or dados.get("shortName"),
                tipo=dados.get("instrumentType"),
            )
        except YFTickerMissingError:
            return MotivoFalha.NAO_ENCONTRADO
        except Exception as erro:  # rede, limite de uso ou resposta inesperada
            log.warning("Yahoo falhou para %s: %s", ticker, type(erro).__name__)
            return MotivoFalha.INDISPONIVEL
