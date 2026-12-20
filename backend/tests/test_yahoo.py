import time
from datetime import datetime
from decimal import Decimal

import pandas as pd
import pytest
from yfinance.exceptions import YFPricesMissingError, YFRateLimitError

from app.mercado import yahoo
from app.mercado.base import MotivoFalha
from app.mercado.yahoo import ProvedorYahoo


class FonteFalsa:
    """Imita yfinance.Ticker com os formatos observados no Yahoo real."""

    respostas: dict = {}

    def __init__(self, ticker):
        self.resposta = self.respostas[ticker]

    def history(self, **_):
        if callable(self.resposta):
            self.resposta()
        fechamentos, self.history_metadata = self.resposta
        datas = pd.date_range(datetime(2026, 12, 14), periods=len(fechamentos))
        return pd.DataFrame({"Close": fechamentos}, index=datas)


@pytest.fixture
def respostas(monkeypatch):
    monkeypatch.setattr(yahoo.yf, "Ticker", FonteFalsa)
    monkeypatch.setattr(FonteFalsa, "respostas", {})
    return FonteFalsa.respostas


def levantar(erro):
    def acao():
        raise erro

    return acao


def test_converte_sem_ruido_de_float(respostas):
    meta = {"currency": "USD", "regularMarketPrice": 670.7, "longName": "VOO ETF", "instrumentType": "ETF"}
    respostas["VOO"] = ([639.0, 660.9500122070312, float("nan"), 670.7000122070312], meta)
    dados = ProvedorYahoo().cotacoes(["VOO"])["VOO"]
    assert (dados.preco, dados.fechamento_anterior) == (Decimal("670.7"), Decimal("660.95"))
    assert (dados.moeda, dados.nome) == ("USD", "VOO ETF")


def test_falha_de_um_ticker_nao_afeta_os_outros(respostas):
    respostas |= {
        "OK": ([1.0], {"currency": "USD", "regularMarketPrice": 2.5}),
        "SUMIU": levantar(YFPricesMissingError("SUMIU", "")),
        "LIMITE": levantar(YFRateLimitError()),
        "REDE": levantar(ConnectionError()),
        "VAZIO": ([], {}),
    }
    resultado = ProvedorYahoo().cotacoes([*respostas, "A B/C"])
    assert resultado.pop("OK").preco == Decimal("2.5")
    assert resultado == {
        "SUMIU": MotivoFalha.NAO_ENCONTRADO,
        "LIMITE": MotivoFalha.INDISPONIVEL,
        "REDE": MotivoFalha.INDISPONIVEL,
        "VAZIO": MotivoFalha.NAO_ENCONTRADO,
        "A B/C": MotivoFalha.NAO_ENCONTRADO,
    }


def test_respeita_o_tempo_total(respostas):
    respostas["LENTO"] = lambda: time.sleep(0.5)
    inicio = time.monotonic()
    assert ProvedorYahoo(tempo_total=0.05).cotacoes(["LENTO"]) == {"LENTO": MotivoFalha.INDISPONIVEL}
    assert time.monotonic() - inicio < 0.4


# Fundamentos

ANOS = [pd.Timestamp(f"{ano}-12-31") for ano in (2025, 2024, 2023, 2022, 2021)]


def empresa(escala=1.0, **info):
    """Lucro por ação de 1 a 4, preço 20 e patrimônio de 1000 (na moeda do balanço, `escala`)."""

    class Fonte:
        income_stmt = pd.DataFrame(
            [[400 * escala, 300 * escala, 200 * escala, 100 * escala, float("nan")],
             [4 * escala, 3 * escala, 2 * escala, 1 * escala, float("nan")]],
            index=["Net Income", "Diluted EPS"], columns=ANOS,
        )
        balance_sheet = pd.DataFrame([[1000 * escala] * 5], index=["Stockholders Equity"], columns=ANOS)

        def __init__(self, _):
            self.info = {
                "quoteType": "EQUITY", "industry": "Steel", "trailingEps": 4.0, "returnOnEquity": 0.4,
                "debtToEquity": 84.286, "trailingPE": 5, "priceToBook": 2, "marketCap": 2000, "pegRatio": 0.9,
                "fiftyTwoWeekHigh": 30, "twoHundredDayAverage": 22,
            } | info

        def history(self, **_):
            datas = pd.date_range("2021-01-01", "2026-12-01", freq="MS")
            return pd.DataFrame({"Close": [20.0] * len(datas)}, index=datas)

    return Fonte


def fundamentos(monkeypatch, fonte):
    monkeypatch.setattr(yahoo.yf, "Ticker", fonte)
    return ProvedorYahoo().fundamentos(["X"])["X"]


def test_fundamentos_de_empresa(monkeypatch):
    f = fundamentos(monkeypatch, empresa())
    assert f.divida_patrimonio == Decimal("0.84286")
    assert f.roes_anuais == tuple(Decimal(v) for v in ("0.1", "0.2", "0.3", "0.4"))
    assert f.crescimento_lucro == Decimal("0.58740105") and f.anos_em_alta == 1  # 4^(1/3) - 1
    assert f.pl_historico == Decimal("8.3333333")  # mediana de 20, 10, 6.67 e 5
    assert not f.prejuizo and not f.financeira


def test_balanco_em_outra_moeda_nao_gera_pl_historico(monkeypatch):
    f = fundamentos(monkeypatch, empresa(escala=1 / 5.5))
    assert f.pl_historico is None
    assert f.roes_anuais[-1] == Decimal("0.4")  # razões dentro do mesmo balanço seguem válidas


def test_fundamentos_de_etf_so_tem_referencias_de_preco(monkeypatch):
    f = fundamentos(monkeypatch, empresa(quoteType="ETF"))
    assert (f.maxima_52s, f.media_200d, f.pl, f.roe) == (30, 22, None, None)


def test_fundamentos_parciais_e_indisponiveis(monkeypatch):
    f = fundamentos(monkeypatch, empresa(trailingEps=-1, trailingPE="Infinity", industry="Banks - Regional"))
    assert f.prejuizo and f.pl is None and f.financeira

    class SemRede:
        def __init__(self, _): ...

        @property
        def info(self):
            raise ConnectionError

    assert fundamentos(monkeypatch, SemRede) == MotivoFalha.INDISPONIVEL
