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
