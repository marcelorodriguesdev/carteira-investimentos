from decimal import Decimal as D

import pytest

from app.dominio.moeda import ZERO, Valor, nas_duas_moedas, percentual, somar
from app.modelos.enums import Moeda


@pytest.mark.parametrize(
    "valor,moeda,cambio,brl,usd",
    [
        ("100", Moeda.USD, "5.6522", "565.22", "100.00"),
        ("100", Moeda.BRL, "5.6522", "100.00", "17.69"),
        ("0.005", Moeda.USD, "5", "0.03", "0.01"),  # converte antes de arredondar
        ("100", Moeda.USD, None, None, "100.00"),
        ("100", Moeda.BRL, None, "100.00", None),
        ("0", Moeda.USD, None, "0.00", "0.00"),
    ],
)
def test_nas_duas_moedas(valor, moeda, cambio, brl, usd):
    resultado = nas_duas_moedas(D(valor), moeda, D(cambio) if cambio else None)
    assert resultado == Valor(brl and D(brl), usd and D(usd))


def test_somar_nao_esconde_parcela_sem_conversao():
    assert somar([Valor(D(1), D(2)), Valor(None, D(3))]) == Valor(None, D(5))
    assert somar([]) == ZERO


def test_percentual():
    assert percentual(Valor(D(1), None), Valor(D(3), None)) == D("33.33")
    assert percentual(Valor(None, D(1)), Valor(None, D(4))) == D("25.00")
    assert percentual(ZERO, ZERO) is None
    assert percentual(Valor(D(1), None), Valor(None, D(1))) is None
