import logging
import math
import re
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, wait
from decimal import Decimal
from statistics import median

import yfinance as yf
from yfinance.exceptions import YFTickerMissingError

from app.dominio.fundamentos import Fundamentos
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


def _metrica(valor) -> Decimal | None:
    """Indicadores podem ser negativos, ao contrário dos preços."""
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        return None
    return Decimal(f"{numero:.8g}") if math.isfinite(numero) else None


def _positiva(valor) -> Decimal | None:
    numero = _metrica(valor)
    return numero if numero is not None and numero > 0 else None


def _por_ano(tabela, linha: str) -> dict:
    """Uma linha do balanço, do ano mais antigo ao mais novo, sem os anos vazios."""
    if tabela is None or linha not in tabela.index:
        return {}
    return {data: float(v) for data, v in sorted(tabela.loc[linha].items()) if math.isfinite(float(v))}


def _crescimento_anual(lucros: list[float]) -> Decimal | None:
    """Taxa composta. Partindo de prejuízo, não existe taxa que faça sentido."""
    if len(lucros) < 3 or lucros[0] <= 0:
        return None
    if lucros[-1] <= 0:
        return Decimal(-1)
    return _metrica((lucros[-1] / lucros[0]) ** (1 / (len(lucros) - 1)) - 1)


def _mesma_moeda(info: dict, patrimonios: list[float]) -> bool:
    """O Yahoo traz balanços da Petrobras e da Vale em dólar sem avisar.

    Compara o patrimônio do balanço com o implícito no P/VP, que segue a moeda da ação.
    """
    valor_mercado, pvp = _positiva(info.get("marketCap")), _positiva(info.get("priceToBook"))
    if not patrimonios or not valor_mercado or not pvp:
        return False
    return 0.4 <= patrimonios[-1] / float(valor_mercado / pvp) <= 2.5


class ProvedorYahoo:
    def __init__(self, tempo_por_ticker: int = 8, tempo_total: int = 20, paralelos: int = 8):
        self.tempo_por_ticker = tempo_por_ticker
        self.tempo_total = tempo_total
        self.paralelos = paralelos

    def cotacoes(self, tickers: list[str]) -> dict[str, DadosCotacao | MotivoFalha]:
        # Um pedido por ticker, em paralelo: é o que traz moeda e nome junto com o preço.
        return self._em_paralelo(self._buscar, tickers, self.tempo_total)

    def fundamentos(self, tickers: list[str]) -> dict[str, Fundamentos | MotivoFalha]:
        return self._em_paralelo(self._buscar_fundamentos, tickers, self.tempo_total + 10)

    def _em_paralelo(self, funcao: Callable, tickers: list[str], tempo_total: int) -> dict:
        if not tickers:
            return {}
        executor = ThreadPoolExecutor(self.paralelos)
        tarefas = {executor.submit(funcao, t): t for t in dict.fromkeys(tickers)}
        prontas, _ = wait(tarefas, timeout=tempo_total)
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

    def _buscar_fundamentos(self, ticker: str) -> Fundamentos | MotivoFalha:
        if not TICKER_VALIDO.fullmatch(ticker):
            return MotivoFalha.NAO_ENCONTRADO
        try:
            fonte = yf.Ticker(ticker)
            info = fonte.info or {}
            referencias = {
                "maxima_52s": _positiva(info.get("fiftyTwoWeekHigh")),
                "media_200d": _positiva(info.get("twoHundredDayAverage")),
            }
            if info.get("quoteType") != "EQUITY":
                return Fundamentos(**referencias) if any(referencias.values()) else MotivoFalha.NAO_ENCONTRADO
            divida = _metrica(info.get("debtToEquity"))
            lpa = _metrica(info.get("trailingEps"))
            return Fundamentos(
                financeira=(info.get("industry") or "").startswith(("Banks", "Insurance")),
                prejuizo=lpa is not None and lpa < 0,
                roe=_metrica(info.get("returnOnEquity")),
                divida_patrimonio=None if divida is None else divida / 100,
                margem_liquida=_metrica(info.get("profitMargins")),
                caixa_livre=_metrica(info.get("freeCashflow")),
                pl=_positiva(info.get("trailingPE")),
                pvp=_metrica(info.get("priceToBook")),
                peg=_positiva(info.get("pegRatio")) or _positiva(info.get("trailingPegRatio")),
                **referencias,
                **self._historico_da_empresa(fonte, ticker, info),
            )
        except Exception as erro:
            if getattr(getattr(erro, "response", None), "status_code", None) == 404:
                return MotivoFalha.NAO_ENCONTRADO
            log.warning("Fundamentos falharam para %s: %s", ticker, type(erro).__name__)
            return MotivoFalha.INDISPONIVEL

    def _historico_da_empresa(self, fonte, ticker: str, info: dict) -> dict:
        """O que depende dos balanços anuais. Sem eles, os indicadores atuais ainda servem."""
        crescimento = _metrica(info.get("earningsGrowth"))
        try:
            resultado, balanco = fonte.income_stmt, fonte.balance_sheet
            lucros = _por_ano(resultado, "Net Income")
            patrimonios = _por_ano(balanco, "Stockholders Equity")
            anuais = list(lucros.values())
            variacoes = list(zip(anuais, anuais[1:], strict=False))
            anual = _crescimento_anual(anuais)
            return {
                "roes_anuais": tuple(
                    _metrica(lucro / patrimonios[ano])
                    for ano, lucro in lucros.items()
                    if patrimonios.get(ano, 0) > 0
                ),
                "crescimento_lucro": crescimento if anual is None else anual,
                "anos_em_alta": _metrica(sum(b > a for a, b in variacoes) / len(variacoes))
                if len(variacoes) >= 2
                else None,
                "pl_historico": self._pl_historico(fonte, _por_ano(resultado, "Diluted EPS"))
                if _mesma_moeda(info, list(patrimonios.values()))
                else None,
            }
        except Exception as erro:
            log.warning("Balanços indisponíveis para %s: %s", ticker, type(erro).__name__)
            return {"crescimento_lucro": crescimento}

    def _pl_historico(self, fonte, lpas: dict) -> Decimal | None:
        """Mediana do P/L no fim de cada exercício."""
        if len(lpas) < 3:
            return None
        mensal = fonte.history(period="5y", interval="1mo", auto_adjust=False, timeout=self.tempo_por_ticker)
        fechamentos = {(d.year, d.month): float(v) for d, v in mensal["Close"].dropna().items()}
        razoes = [
            fechamentos[ano.year, ano.month] / lpa
            for ano, lpa in lpas.items()
            if lpa > 0 and (ano.year, ano.month) in fechamentos
        ]
        return _metrica(median(razoes)) if len(razoes) >= 3 else None
